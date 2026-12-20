"""The players' control panel as declared (v1.2 master spec 6.3 to 6.5;
capture W1 §3 of specs/versions/v1.2/panel-interfaces.md).

The templates and the expansion of `scenario.yaml`'s top-level `panel:`,
and the checks the loader makes on it. This module is the only code that
reads `panel:`: the loader checks the panel through `check`, and the
panel's loop, `render`'s initial state and the page generator read only
`expand`'s result.

- `expand(scenario) -> dict | None`: the expanded panel (capture W1 §3.2),
  None for a scenario without `panel:`.
- `choice_values(choice, today, scenario=None) -> list[str]`: a choice's
  values, a computed one resolved against `today` (capture W1 §3.4); the
  `jobs` tokens read the scenario's scheduler nodes, so they need it.
- `app_database(scenario, node) -> (host, [connection names])`: an
  application's database host and the connections `repoint-apps` moves
  (capture W2 §10.4; spec D792).
- `app_connections(scenario, node) -> [(connection, role)]`: those
  connections, each with its `role:` as seeded (v1.3 capture W1 §1.4).
- `scheduler_job(scenario, node, job, jobs_text=None) -> dict | None`: a
  job of a scheduler node's `jobs.yaml`, as seeded or as a release's.
"""

import datetime
import re
from pathlib import Path

from . import model

# --- The action catalogue (master spec 6.4) ---------------------------------

# Action -> the shape of its arguments:
#   job          <node>/<job> [args...]            options free
#   report       <node>/<job>                      period=<p> (required), on=<node>
#   producer     <node> [stream]
#   jobs         <node>/<job>...                   (at least one)
#   apps         <node>...                         (at least one scheduler node)
#   release      <node>... <release>
#   repoint      <node>... <node>
#   password     <node>... <node>                   (as repoint; v1.3 capture W1 §1.4)
#   maintenance  <node>... [refuse|hold]
ACTIONS = {
    "run-job": "job",
    "run-report": "report",
    "pause-producer": "producer",
    "resume-producer": "producer",
    "pause-jobs": "jobs",
    "resume-jobs": "jobs",
    "freeze-releases": "apps",
    "unfreeze-releases": "apps",
    "deploy-release": "release",
    "repoint-apps": "repoint",
    "maintenance-on": "maintenance",
    "maintenance-off": "apps",
    "set-app-password": "password",
}
MAINTENANCE_FORMS = ("refuse", "hold")

BUTTON_KEYS = ("id", "team", "label", "description", "choice", "valid_in", "moves_to",
               "repeatable", "confirm", "actions", "delay", "ack")
ACK_KEYS = ("running", "done", "failed")
GENERIC_ACK = {"running": "In progress since {time}",
               "done": "Done at {time}",
               "failed": "Failed at {time}"}
TIME_PLACEHOLDER = "time"

ID_RE = re.compile(r"^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$")
CHOICE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
OPTION_RE = re.compile(r"^([a-z][a-z0-9_-]*)=(.*)$")
PLACEHOLDER_RE = re.compile(r"\{([^{}]*)\}")
DELAY_RE = re.compile(r"^([0-9]+)([sm])$")
RELEASE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
PERIOD_TOKEN_RE = re.compile(r"^last-([0-9]+)-(months|weeks|years)$")
JOBS_TOKEN = "jobs"
MAX_PERIODS = 24
SQL_DRIVER = "sql/postgresql"
SCRIPT_SOURCE = "source"             # a script job's connection `on=` points (W2 §10.4)
RELEASES_DIR = "releases"
RELEASE_REPOSITORY = "queries.yaml"   # a release folder holds a full repository (capture W1 §5.2)
LABEL = "scenario.yaml"


# --- The `cutover` template (master spec 6.5; capture W1 §3.5) ---------------

# Each action: (text, condition). Tokens: <apps> one argument per node,
# <held_jobs> one per job, <source> and <target> the nodes, <maintenance>
# the form, <legacy> and <new> the releases. Conditions: "new" and "legacy"
# a release given, "moves" the target another node than the source,
# "held" held jobs given.
CUTOVER_STATES = {"not-started": "Not started", "frozen": "Frozen",
                  "stopped": "Application stopped",
                  "running-on-target": "Running on <target label>",
                  "closed": "Closed"}
CUTOVER_INITIAL = "not-started"
CUTOVER_HOLDER = "freeze"            # the button whose `holds` are held_jobs (spec D794)
CUTOVER_BUTTONS = (
    {"button": "freeze", "label": "Freeze changes",
     "description": "The team stops releasing, stops changing its schemas, and holds the "
                    "scheduled jobs the change could disturb.",
     "valid_in": ["not-started"], "moves_to": "frozen", "repeatable": False, "confirm": None,
     "actions": [("freeze-releases <apps>", None), ("pause-jobs <held_jobs>", "held")],
     "delay": 0,
     "ack": {"running": "Freezing changes since {time}",
             "done": "Changes frozen since {time}",
             "failed": "The freeze failed at {time}"}},
    {"button": "stop", "label": "Stop the application",
     "description": "The go: the team puts the application in maintenance and its writes "
                    "stop. Your downtime starts here.",
     "valid_in": ["frozen"], "moves_to": "stopped", "repeatable": False,
     "confirm": "The application stops taking writes now, until you start it again. "
                "Continue?",
     "actions": [("maintenance-on <apps> <maintenance>", None)],
     "delay": 60,
     "ack": {"running": "Stopping the application since {time}",
             "done": "Application stopped since {time}",
             "failed": "Stopping the application failed at {time}"}},
    {"button": "start", "label": "Start the application on <target label>",
     "description": "Your side is done and checked: the team switches the application to "
                    "<target label>, with its new release where there is one, and starts it. "
                    "Your downtime ends here.",
     "valid_in": ["stopped"], "moves_to": "running-on-target", "repeatable": False,
     "confirm": "The application starts on <target label> now. Continue?",
     "actions": [("deploy-release <apps> <new>", "new"),
                 ("repoint-apps <apps> <target>", "moves"),
                 ("maintenance-off <apps>", None)],
     "delay": 120,
     "ack": {"running": "Starting the application on <target label> since {time}",
             "done": "Running on <target label> since {time}",
             "failed": "Starting the application on <target label> failed at {time}"}},
    {"button": "rollback", "label": "Roll back to <source label>",
     "description": "The no-go: the team puts the application back on <source label> and "
                    "starts it there. The freeze stays, so you can try again.",
     "valid_in": ["stopped", "running-on-target"], "moves_to": "frozen", "repeatable": True,
     "confirm": "The application goes back to <source label> now. Continue?",
     "actions": [("deploy-release <apps> <legacy>", "legacy"),
                 ("repoint-apps <apps> <source>", "moves"),
                 ("maintenance-off <apps>", None)],
     "delay": 60,
     "ack": {"running": "Rolling back to <source label> since {time}",
             "done": "Running on <source label> since {time}",
             "failed": "Rolling back to <source label> failed at {time}"}},
    {"button": "close", "label": "Close the change",
     "description": "You are finished, done or not: the team lifts the freeze and releases "
                    "the held jobs. After it, these buttons are locked.",
     "valid_in": ["frozen", "running-on-target"], "moves_to": "closed", "repeatable": False,
     "confirm": None,
     "actions": [("resume-jobs <held_jobs>", "held"), ("unfreeze-releases <apps>", None)],
     "delay": 0,
     "ack": {"running": "Closing the change since {time}",
             "done": "Change closed at {time}",
             "failed": "Closing the change failed at {time}"}},
)
# `credentials: true` adds this button after stop (v1.3 master spec 7; capture
# W1 §1.4). Its valid_in keeps a state only while it is the initial one or
# another remaining button's moves_to.
CUTOVER_PASSWORD_AFTER = "stop"
CUTOVER_PASSWORD_BUTTON = {
    "button": "password",
    "label": "Give the application team the new password for <target label>",
    "description": "The team takes the new password you left for each of its roles in "
                   "~/panel/app-passwords/<target>/ and uses it from its next start on "
                   "<target label>. The application keeps running meanwhile.",
    "valid_in": ["not-started", "frozen", "stopped"], "moves_to": None, "repeatable": True,
    "confirm": None,
    "actions": [("set-app-password <apps> <target>", None)],
    "delay": 0,
    "ack": {"running": "Giving the application team the new password since {time}",
            "done": "The application team holds a new password for <target label> since {time}",
            "failed": "Giving the new password failed at {time}"}}
CUTOVER_PARAMETERS = ("template", "team", "apps", "source", "target", "maintenance",
                      "releases", "held_jobs", "override", "credentials")
TEMPLATES = ("cutover",)


# --- The scenario's context ---------------------------------------------------

class _Context:
    """What the checks look up: the nodes, the scheduler nodes' jobs, the
    release folders."""

    def __init__(self, data, sdir):
        self.data = data
        self.sdir = Path(sdir) if sdir is not None else None
        nodes = data.get("nodes")
        self.nodes = [n for n in nodes if isinstance(n, dict)] if isinstance(nodes, list) else []
        self.names = [n.get("name") for n in self.nodes]
        self.schedulers = [n.get("name") for n in self.nodes if model.is_scheduler_node(n)]

    def _seed(self, node, fname):
        by_name = {n.get("name"): n for n in self.nodes}
        if node not in self.schedulers or self.sdir is None:
            return {}
        return model._dict(model._seed_yaml(by_name[node], self.sdir, fname))

    def job_entries(self, node):
        """A scheduler node's jobs as seeded, in jobs.yaml's order."""
        jobs = self._seed(node, "jobs.yaml").get("jobs")
        return [j for j in jobs if isinstance(j, dict)
                and isinstance(j.get("name"), str)] if isinstance(jobs, list) else []

    def jobs(self, node):
        """A scheduler node's job names, in jobs.yaml's order."""
        return [j["name"] for j in self.job_entries(node)]

    def app_database(self, node):
        """(database host, [connection names]) of a scheduler node as seeded
        (W2 §10.4): the host is the target host of the first SQL connection
        a stream names, else the first a job names; the connections, every
        SQL connection on that host. (None, []) when it has none."""
        schedule = self._seed(node, "schedule.yaml")
        conns = model._dict(schedule.get("connections"))
        sql = {name: _target_host(c.get("target")) for name, c in conns.items()
               if isinstance(c, dict) and c.get("driver") == SQL_DRIVER
               and _target_host(c.get("target"))}
        named = [s.get("connection") for s in model._list(schedule.get("streams"))
                 if isinstance(s, dict)]
        for job in self.job_entries(node):
            named += job_connections(job)
        host = next((sql[name] for name in named if isinstance(name, str) and name in sql),
                    None)
        if host is None:
            return None, []
        return host, [name for name, h in sql.items() if h == host]

    def release_problem(self, release, node):
        """Why `releases/<release>/<node>/` is not a release folder, or None."""
        if self.sdir is None:
            return None
        folder = self.sdir / RELEASES_DIR / release / node
        if not folder.is_dir():
            return f"{RELEASES_DIR}/{release}/{node}/: missing folder"
        if not (folder / RELEASE_REPOSITORY).is_file():
            return (f"{RELEASES_DIR}/{release}/{node}/{RELEASE_REPOSITORY}: missing file (a "
                    "release folder holds a full repository)")
        return None


def _target_host(target):
    """A connection's target host, `<host>:<port>/<database>`'s host."""
    if not isinstance(target, str):
        return None
    return target.partition("/")[0].partition(":")[0] or None


def job_connections(job):
    """The connections a job names: its `connection:`, or a script job's
    `connections:` values, in order."""
    if "connections" in job:
        return [c for c in model._dict(job.get("connections")).values() if isinstance(c, str)]
    return [job["connection"]] if isinstance(job.get("connection"), str) else []


# --- Public interface ----------------------------------------------------------

def expand(scenario):
    """The expanded panel of a loaded scenario (capture W1 §3.2), or None
    for a scenario without `panel:`."""
    return _expand(scenario.data, scenario.dir, [])


def check(data, sdir, out):
    """The loader's checks of `panel:` (master spec 6.3, 6.5): every missing
    item appended to `out`; the expanded panel, or None when absent."""
    return _expand(data, sdir, out)


def app_database(scenario, node):
    """(database host, [connection names]) of the scheduler node `node`, as
    seeded (capture W2 §10.4; spec D792): what `repoint-apps` moves on it;
    (None, []) when it has no database connection."""
    return _Context(scenario.data, scenario.dir).app_database(node)


def app_connections(scenario, node):
    """[(connection, role)] of the scheduler node `node`: the connections
    `app_database` lists, each with its `role:` in schedule.yaml as seeded
    (v1.3 capture W1 §1.4); [] for a node with none."""
    ctx = _Context(scenario.data, scenario.dir)
    _, names = ctx.app_database(node)
    conns = model._dict(ctx._seed(node, "schedule.yaml").get("connections"))
    return [(name, model._dict(conns.get(name)).get("role")) for name in names]


def scheduler_job(scenario, node, job, jobs_text=None):
    """The job `job` of scheduler node `node`: from `jobs_text` (a release's
    jobs.yaml) when given, else as seeded; None when absent."""
    if jobs_text is not None:
        try:
            jobs = model._dict(model.yaml.safe_load(jobs_text)).get("jobs")
        except model.yaml.YAMLError:
            jobs = None
        entries = [j for j in jobs if isinstance(j, dict)] if isinstance(jobs, list) else []
    else:
        entries = _Context(scenario.data, scenario.dir).job_entries(node)
    return next((j for j in entries if j.get("name") == job), None)


def button_ids(panel):
    """The declared button ids of an expanded panel ([] for None)."""
    return [b["id"] for b in panel["buttons"]] if panel else []


def parse_action(text):
    """An action written as one string, `<action> <word>...` (capture W1
    §3.3): {"action", "args", "options"}; a word `<name>=<value>` is an
    option, any other an argument, in order."""
    words = str(text).split()
    action = {"action": words[0] if words else "", "args": [], "options": {}}
    for word in words[1:]:
        m = OPTION_RE.match(word)
        if m:
            action["options"][m.group(1)] = m.group(2)
        else:
            action["args"].append(word)
    return action


def choice_values(choice, today, scenario=None):
    """A choice's values (capture W1 §3.4): a fixed list as written; a
    period token's periods, the newest first, the period containing `today`
    (a datetime.date, the customer's date) excluded; `jobs` and
    `jobs:<node>` the scheduler jobs, in jobs.yaml's order, which need the
    loaded `scenario`."""
    values = choice["values"]
    if isinstance(values, list):
        return list(values)
    token = values["computed"]
    m = PERIOD_TOKEN_RE.match(token)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        if unit == "months":
            out, year, month = [], today.year, today.month
            for _ in range(n):
                month -= 1
                if month == 0:
                    year, month = year - 1, 12
                out.append(f"{year:04d}-{month:02d}")
            return out
        if unit == "weeks":
            monday = today - datetime.timedelta(days=today.weekday())
            out = []
            for k in range(1, n + 1):
                year, week, _ = (monday - datetime.timedelta(weeks=k)).isocalendar()
                out.append(f"{year:04d}-W{week:02d}")
            return out
        return [f"{today.year - k:04d}" for k in range(1, n + 1)]
    if scenario is None:
        raise ValueError(f"choice values {token}: the scenario's jobs are needed")
    ctx = _Context(scenario.data, scenario.dir)
    nodes = ctx.schedulers if token == JOBS_TOKEN else [token.partition(":")[2]]
    return [f"{node}/{job}" for node in nodes for job in ctx.jobs(node)]


# --- Expansion and checks --------------------------------------------------------

def _expand(data, sdir, out):
    panel = model._dict(data).get("panel")
    if panel is None:
        return None
    if not isinstance(panel, dict):
        out.append(f"{LABEL}: panel: not a mapping")
        return None
    ctx = _Context(data, sdir)
    for key in panel:
        if key not in ("teams", "states", "use", "buttons"):
            out.append(f"{LABEL}: panel.{key}: not a key of panel (teams, states, use, buttons)")
    teams = _teams(panel.get("teams"), out)
    names, initial = {}, None
    buttons = []
    uses = panel.get("use")
    if "use" in panel and not isinstance(uses, list):
        out.append(f"{LABEL}: panel.use: not a list of templates")
    for i, use in enumerate(uses if isinstance(uses, list) else []):
        p = f"panel.use[{i}]"
        if not isinstance(use, dict):
            out.append(f"{LABEL}: {p}: not a mapping")
            continue
        template = use.get("template")
        if template not in TEMPLATES:
            out.append(f"{LABEL}: {p}.template: {template!r} is not a template "
                       f"({', '.join(TEMPLATES)})")
            continue
        t_buttons, t_names, t_initial = _cutover(use, ctx, f"panel.use[{template}]", out)
        buttons.extend(t_buttons)
        for state, name in t_names.items():
            names.setdefault(state, name)
        initial = initial or t_initial
    states = panel.get("states")
    if "states" in panel:
        s_names, s_initial = _states(states, out)
        names.update(s_names)
        initial = s_initial or initial
    written = panel.get("buttons")
    if "buttons" in panel and not isinstance(written, list):
        out.append(f"{LABEL}: panel.buttons: not a list of buttons")
    for i, raw in enumerate(written if isinstance(written, list) else []):
        p = f"panel.buttons[{model._item_label(raw, i)}]"
        if not isinstance(raw, dict):
            out.append(f"{LABEL}: {p}: not a mapping")
            continue
        for key in raw:
            if key not in BUTTON_KEYS:
                out.append(f"{LABEL}: {p}.{key}: not a field of a button "
                           f"({', '.join(BUTTON_KEYS)})")
        # a missing field is the template schema's to report (scenario.yaml's panel:)
        if "id" in raw and not (isinstance(raw["id"], str) and ID_RE.match(raw["id"])):
            out.append(f"{LABEL}: {p}.id: {raw['id']!r} is not lowercase letters, digits and "
                       "hyphens starting with a letter")
        buttons.append(_button(raw, raw.get("id"), None, {}, p, out))
    if not buttons:
        out.append(f"{LABEL}: panel: no button (a panel declares buttons: or uses a template)")
    _check_buttons(buttons, teams, names, initial, ctx, out)
    return {"teams": teams, "states": {"initial": initial, "names": names},
            "buttons": buttons}


def _teams(teams, out):
    if teams is None:
        return {}                            # missing: the template schema's to report
    if not isinstance(teams, dict) or not teams:
        out.append(f"{LABEL}: panel.teams: not a map of team id -> in-world name")
        return {}
    result = {}
    for tid, name in teams.items():
        if not (isinstance(tid, str) and ID_RE.match(tid)):
            out.append(f"{LABEL}: panel.teams.{tid}: not a team id (lowercase letters, digits "
                       "and hyphens)")
        elif not (isinstance(name, str) and name.strip()):
            out.append(f"{LABEL}: panel.teams.{tid}: not an in-world name")
        else:
            result[tid] = name
    return result


def _states(states, out):
    if not isinstance(states, dict):
        out.append(f"{LABEL}: panel.states: not {{initial, names}}")
        return {}, None
    for key in states:
        if key not in ("initial", "names"):
            out.append(f"{LABEL}: panel.states.{key}: not a key of states (initial, names)")
    names = states.get("names")
    result = {}
    if not isinstance(names, dict) or not names:
        out.append(f"{LABEL}: panel.states.names: not a map of state -> display name")
    else:
        for state, name in names.items():
            if not (isinstance(state, str) and ID_RE.match(state)):
                out.append(f"{LABEL}: panel.states.names.{state}: not a state id (lowercase "
                           "letters, digits and hyphens)")
            elif not (isinstance(name, str) and name.strip()):
                out.append(f"{LABEL}: panel.states.names.{state}: not a display name")
            else:
                result[state] = name
    initial = states.get("initial")
    if initial is not None and not isinstance(initial, str):
        out.append(f"{LABEL}: panel.states.initial: {initial!r} is not a state")
        initial = None
    return result, initial


def _substitute(text, tokens):
    if not isinstance(text, str):
        return text
    for token, value in tokens.items():
        if isinstance(value, str):
            text = text.replace(token, value)
    return text


def _actions(written, tokens, p, out):
    """Written actions (strings) as expanded actions, the template's list
    tokens (<apps>, <held_jobs>) one argument per item."""
    if not isinstance(written, list) or not written:
        out.append(f"{LABEL}: {p}.actions: not a non-empty list of actions")
        return []
    actions = []
    for i, text in enumerate(written):
        if not isinstance(text, str) or not text.strip():
            out.append(f"{LABEL}: {p}.actions[{i}]: not an action (`<action> <word>...`)")
            continue
        words = []
        for word in text.split():
            value = tokens.get(word)
            if isinstance(value, list):
                words.extend(value)
            elif isinstance(value, str):
                words.append(value)
            else:
                words.append(_substitute(word, tokens))
        actions.append(parse_action(" ".join(words)))
    return actions


def _button(raw, bid, template, tokens, p, out):
    """A button with every field present and every default filled in
    (capture W1 §3.2); its problems of form appended to `out`."""
    button = {"id": bid, "team": raw.get("team")}
    for key in ("label", "description"):
        value = _substitute(raw.get(key), tokens)
        if key in raw and not (isinstance(value, str) and value.strip()):
            out.append(f"{LABEL}: {p}.{key}: not a text")
        button[key] = value
    button["choice"] = _choice(raw.get("choice"), p, out) if raw.get("choice") is not None \
        else None
    valid_in = raw.get("valid_in", "any")
    if valid_in != "any" and not (isinstance(valid_in, list) and valid_in
                                  and all(isinstance(s, str) for s in valid_in)):
        out.append(f"{LABEL}: {p}.valid_in: {valid_in!r} is neither any nor a list of states")
        valid_in = "any"
    button["valid_in"] = list(valid_in) if isinstance(valid_in, list) else valid_in
    moves_to = raw.get("moves_to")
    if moves_to is not None and not isinstance(moves_to, str):
        out.append(f"{LABEL}: {p}.moves_to: {moves_to!r} is not a state")
        moves_to = None
    button["moves_to"] = moves_to
    repeatable = raw.get("repeatable", False)
    if not isinstance(repeatable, bool):
        out.append(f"{LABEL}: {p}.repeatable: not a boolean")
        repeatable = False
    button["repeatable"] = repeatable
    confirm = _substitute(raw.get("confirm"), tokens)
    if confirm is not None and not (isinstance(confirm, str) and confirm.strip()):
        out.append(f"{LABEL}: {p}.confirm: not a text")
        confirm = None
    button["confirm"] = confirm
    button["actions"] = _actions(raw.get("actions"), tokens, p, out) if "actions" in raw \
        else []
    button["delay"] = _delay(raw.get("delay", 0), p, out)
    button["ack"] = _ack(raw.get("ack"), tokens, p, out)
    button["template"] = template
    button["holds"] = []
    return button


def _delay(value, p, out):
    if value == 0 and not isinstance(value, bool):
        return 0
    m = DELAY_RE.match(value) if isinstance(value, str) else None
    if m is None:
        out.append(f"{LABEL}: {p}.delay: {value!r} is not <n>s or <n>m (game time)")
        return 0
    return int(m.group(1)) * (60 if m.group(2) == "m" else 1)


def _ack(value, tokens, p, out):
    ack = dict(GENERIC_ACK)
    if value is None:
        return ack
    if not isinstance(value, dict):
        out.append(f"{LABEL}: {p}.ack: not a map of {', '.join(ACK_KEYS)} -> text")
        return ack
    for key, text in value.items():
        if key not in ACK_KEYS:
            out.append(f"{LABEL}: {p}.ack.{key}: not one of {', '.join(ACK_KEYS)}")
        elif not (isinstance(text, str) and text.strip()):
            out.append(f"{LABEL}: {p}.ack.{key}: not a text")
        else:
            ack[key] = _substitute(text, tokens)
    return ack


def _choice(value, p, out):
    if not isinstance(value, dict):
        out.append(f"{LABEL}: {p}.choice: not {{name, label, values}}")
        return None
    for key in value:
        if key not in ("name", "label", "values"):
            out.append(f"{LABEL}: {p}.choice.{key}: not a key of choice (name, label, values)")
    name, label, values = value.get("name"), value.get("label"), value.get("values")
    if not (isinstance(name, str) and CHOICE_NAME_RE.match(name)) or name == TIME_PLACEHOLDER:
        out.append(f"{LABEL}: {p}.choice.name: {name!r} is not a name ([a-z][a-z0-9_]*, never "
                   f"{TIME_PLACEHOLDER})")
    if not (isinstance(label, str) and label.strip()):
        out.append(f"{LABEL}: {p}.choice.label: not a text")
    if isinstance(values, list):
        if not values or not all(isinstance(v, (str, int)) and not isinstance(v, bool)
                                 for v in values):
            out.append(f"{LABEL}: {p}.choice.values: not a non-empty list of values")
        elif len({str(v) for v in values}) != len(values):
            out.append(f"{LABEL}: {p}.choice.values: a value listed twice")
        values = [str(v) for v in values if isinstance(v, (str, int))]
    elif isinstance(values, str):
        problem = _token_problem(values)
        if problem:
            out.append(f"{LABEL}: {p}.choice.values: {problem}")
        values = {"computed": values}
    else:
        out.append(f"{LABEL}: {p}.choice.values: neither a list of values nor a computed token "
                   "(last-12-months, jobs)")
        values = []
    return {"name": name, "label": label, "values": values}


def _token_problem(token):
    m = PERIOD_TOKEN_RE.match(token)
    if m:
        n = int(m.group(1))
        return None if 1 <= n <= MAX_PERIODS else \
            f"{token}: n from 1 to {MAX_PERIODS}"
    if token == JOBS_TOKEN or token.startswith(JOBS_TOKEN + ":"):
        return None                          # jobs:<node>'s node: checked with the buttons
    return (f"{token} is not a computed token (last-<n>-months, last-<n>-weeks, "
            "last-<n>-years, jobs, jobs:<node>)")


def _release_name(value):
    """A release written as its name or its folder (`releases/<name>/`)."""
    if not isinstance(value, str):
        return None
    name = value.strip("/")
    if name.startswith(RELEASES_DIR + "/"):
        name = name[len(RELEASES_DIR) + 1:]
    return name if RELEASE_RE.match(name) else None


def _endpoint(value, what, p, ctx, out):
    if not (isinstance(value, dict) and set(value) == {"node", "label"}):
        out.append(f"{LABEL}: {p}.{what}: not {{node, label}}")
        return None
    if value["node"] not in ctx.names:
        out.append(f"{LABEL}: {p}.{what}.node: {value['node']} is not a node")
    if not (isinstance(value["label"], str) and value["label"].strip()):
        out.append(f"{LABEL}: {p}.{what}.label: not a text")
        return None
    return value


def _cutover(use, ctx, p, out):
    """The `cutover` template's buttons and states for one `use:` entry
    (master spec 6.5; capture W1 §3.5), its overrides applied."""
    for key in use:
        if key not in CUTOVER_PARAMETERS:
            out.append(f"{LABEL}: {p}.{key}: not a parameter of cutover "
                       f"({', '.join(CUTOVER_PARAMETERS[1:])})")
    for key in ("team", "apps", "source", "target"):
        if key not in use:
            out.append(f"{LABEL}: {p}.{key}: missing (required by cutover)")
    apps = use.get("apps")
    if "apps" in use and not (isinstance(apps, list) and apps
                              and all(isinstance(a, str) for a in apps)):
        out.append(f"{LABEL}: {p}.apps: not a non-empty list of scheduler nodes")
        apps = []
    apps = apps if isinstance(apps, list) else []
    source = _endpoint(use.get("source"), "source", p, ctx, out) if "source" in use else None
    target = _endpoint(use.get("target"), "target", p, ctx, out) if "target" in use else None
    maintenance = use.get("maintenance", "refuse")
    if maintenance not in MAINTENANCE_FORMS:
        out.append(f"{LABEL}: {p}.maintenance: {maintenance!r} is not "
                   f"{' or '.join(MAINTENANCE_FORMS)}")
    releases = use.get("releases") or {}
    if "releases" in use and not (isinstance(releases, dict)
                                  and set(releases) <= {"legacy", "new"}):
        out.append(f"{LABEL}: {p}.releases: not {{legacy, new}} (release folders)")
        releases = {}
    named = {}
    for which, value in releases.items() if isinstance(releases, dict) else ():
        name = _release_name(value)
        if name is None:
            out.append(f"{LABEL}: {p}.releases.{which}: {value!r} is not a release folder "
                       "(releases/<release>/)")
        else:
            named[which] = name
    held = use.get("held_jobs") or []
    if "held_jobs" in use and not (isinstance(held, list)
                                   and all(isinstance(j, str) for j in held)):
        out.append(f"{LABEL}: {p}.held_jobs: not a list of <node>/<job>")
        held = []
    tokens = {"<apps>": [str(a) for a in apps], "<held_jobs>": list(held),
              "<source>": (source or {}).get("node"), "<target>": (target or {}).get("node"),
              "<source label>": (source or {}).get("label"),
              "<target label>": (target or {}).get("label"),
              "<maintenance>": maintenance if maintenance in MAINTENANCE_FORMS else None,
              "<legacy>": named.get("legacy"), "<new>": named.get("new")}
    holds = {"new": "new" in named, "legacy": "legacy" in named, "held": bool(held),
             "moves": source is not None and target is not None
             and source["node"] != target["node"]}
    credentials = use.get("credentials", False)
    if not isinstance(credentials, bool):
        out.append(f"{LABEL}: {p}.credentials: {credentials!r} is not true or false")
        credentials = False
    elif credentials and source is not None and target is not None \
            and source["node"] == target["node"]:
        out.append(f"{LABEL}: {p}.credentials: the target is the source ({target['node']}): no "
                   "repoint takes a staged password")
    specs = []
    for spec in CUTOVER_BUTTONS:
        specs.append(spec)
        if credentials and spec["button"] == CUTOVER_PASSWORD_AFTER:
            specs.append(CUTOVER_PASSWORD_BUTTON)
    overrides = use.get("override") or {}
    if "override" in use and not isinstance(overrides, dict):
        out.append(f"{LABEL}: {p}.override: not a map of button -> fields")
        overrides = {}
    known = [b["button"] for b in specs]
    for name in overrides:
        if name not in known:
            out.append(f"{LABEL}: {p}.override.{name}: not a button of cutover "
                       f"({', '.join(known)})")
    buttons = []
    password = None
    for spec in specs:
        name = spec["button"]
        raw = {key: value for key, value in spec.items() if key != "button"}
        raw["team"] = use.get("team")
        raw["actions"] = [text for text, condition in spec["actions"]
                          if condition is None or holds[condition]]
        raw["delay"] = f"{spec['delay']}s" if spec["delay"] else 0
        override = overrides.get(name)
        bp = f"{p}.override.{name}"
        if override is not None:
            if not isinstance(override, dict):
                out.append(f"{LABEL}: {bp}: not a map of fields, or {{drop: true}}")
                override = {}
            if override.get("drop") is True:
                if set(override) != {"drop"}:
                    out.append(f"{LABEL}: {bp}: drop: true with other fields")
                continue
            for key, value in override.items():
                if key in ("id", "template") or key not in BUTTON_KEYS:
                    out.append(f"{LABEL}: {bp}.{key}: not a field an override sets "
                               f"({', '.join(k for k in BUTTON_KEYS if k != 'id')}, or drop)")
                else:
                    raw[key] = value
        button = _button(raw, f"cutover-{name}", "cutover", tokens,
                         bp if override else f"{p}.{name}", out)
        if name == CUTOVER_HOLDER:
            button["holds"] = [str(j) for j in held]       # a player field (spec D794)
        if spec is CUTOVER_PASSWORD_BUTTON and "valid_in" not in (override or {}):
            password = button
        buttons.append(button)
    if password is not None and isinstance(password["valid_in"], list):
        reached = {CUTOVER_INITIAL} | {b["moves_to"] for b in buttons if b is not password}
        password["valid_in"] = [s for s in password["valid_in"] if s in reached]
    for app in apps:
        if source is None or app not in ctx.schedulers:
            continue
        host, _ = ctx.app_database(app)
        if host is None and not holds["moves"]:
            out.append(f"{LABEL}: {p}.apps: {app} has no database connection (no "
                       f"{SQL_DRIVER} connection its streams or jobs name)")
        elif host is not None and host != source["node"]:
            out.append(f"{LABEL}: {p}.apps: {app}'s database host is {host}, not the source "
                       f"{source['node']} (spec D792)")
    target_label = (target or {}).get("label") or "<target label>"
    used = {CUTOVER_INITIAL} | {b["moves_to"] for b in buttons} | {
        s for b in buttons if isinstance(b["valid_in"], list) for s in b["valid_in"]}
    names = {state: display.replace("<target label>", target_label)
             for state, display in CUTOVER_STATES.items() if state in used}
    return buttons, names, CUTOVER_INITIAL


def _check_buttons(buttons, teams, names, initial, ctx, out):
    """The panel's whole checks (master spec 6.3): ids unique, teams
    declared, states declared and reachable, actions in the catalogue with
    arguments naming existing nodes, jobs and release folders."""
    ids = [b["id"] for b in buttons]
    for bid in sorted({i for i in ids if ids.count(i) > 1 and i is not None}):
        out.append(f"{LABEL}: panel: button {bid}: declared twice")
    if names and initial is None:
        out.append(f"{LABEL}: panel.states.initial: missing (the panel declares states)")
    elif initial is not None and initial not in names:
        out.append(f"{LABEL}: panel.states.initial: {initial} is not a declared state")
    for b in buttons:
        p = f"panel: button {b['id']}"
        if b["team"] is not None and b["team"] not in teams:
            out.append(f"{LABEL}: {p}: team {b['team']} is not declared (panel.teams)")
        for state in b["valid_in"] if isinstance(b["valid_in"], list) else []:
            if state not in names:
                out.append(f"{LABEL}: {p}: valid_in {state} is not a declared state")
        if b["moves_to"] is not None and b["moves_to"] not in names:
            out.append(f"{LABEL}: {p}: moves_to {b['moves_to']} is not a declared state")
        choice = b["choice"]
        allowed = {TIME_PLACEHOLDER} | ({choice["name"]} if choice else set())
        for key, text in b["ack"].items():
            for name in PLACEHOLDER_RE.findall(text):
                if name not in allowed:
                    out.append(f"{LABEL}: {p}: ack.{key}: {{{name}}} is neither {{time}} nor "
                               "the button's choice")
        if choice and isinstance(choice["values"], dict):
            token = choice["values"]["computed"]
            if token.startswith(JOBS_TOKEN + ":") and \
                    token.partition(":")[2] not in ctx.schedulers:
                out.append(f"{LABEL}: {p}: choice.values {token}: "
                           f"{token.partition(':')[2]} is not a scheduler node")
        for action in b["actions"]:
            _check_action(action, choice, ctx, p, out)
    if initial in names:
        reached, grew = {initial}, True
        while grew:
            grew = False
            for b in buttons:
                if b["moves_to"] in names and b["moves_to"] not in reached and (
                        b["valid_in"] == "any" or reached.intersection(b["valid_in"])):
                    reached.add(b["moves_to"])
                    grew = True
        for state in names:
            if state not in reached:
                out.append(f"{LABEL}: panel.states: {state} is never reached (no button moves "
                           f"to it from a reachable state, starting at {initial})")


def _variants(word, choice):
    """A word with its placeholders substituted for each of a fixed
    choice's values; [] when it holds a computed choice's placeholder
    (checked at a press)."""
    found = PLACEHOLDER_RE.findall(word)
    if not found:
        return [word]
    if choice and isinstance(choice["values"], list):
        return [word.replace("{" + choice["name"] + "}", v) for v in choice["values"]]
    return []


def _check_action(action, choice, ctx, p, out):
    name = action["action"]
    where = f"{LABEL}: {p}: action {name}"
    kind = ACTIONS.get(name)
    if kind is None:
        out.append(f"{LABEL}: {p}: action {name} is not in the catalogue "
                   f"({', '.join(ACTIONS)})")
        return
    for word in action["args"] + list(action["options"].values()):
        for placeholder in PLACEHOLDER_RE.findall(word):
            if not choice or placeholder != choice["name"]:
                out.append(f"{where}: {{{placeholder}}} is not the button's choice")
    args, options = action["args"], action["options"]
    allowed = {"report": ("period", "on")}.get(kind, ())
    if kind != "job":
        for option in options:
            if option not in allowed:
                out.append(f"{where}: option {option}= is not one it takes")
    if kind in ("job", "report"):
        if not args:
            out.append(f"{where}: no <node>/<job>")
        else:
            _check_jobs(args[:1], choice, ctx, where, out)
        if kind == "report":
            if len(args) > 1:
                out.append(f"{where}: {' '.join(args[1:])}: run-report takes one <node>/<job>")
            if "period" not in options:
                out.append(f"{where}: period=<p> missing")
            if "on" in options:
                _check_nodes([options["on"]], choice, ctx, where, out, scheduler=False)
                _check_report_on(args[:1], choice, ctx, where, out)
        return
    if kind == "producer":
        if not args or len(args) > 2:
            out.append(f"{where}: takes <node> [stream]")
        else:
            _check_nodes(args[:1], choice, ctx, where, out)
        return
    if kind == "jobs":
        if not args:
            out.append(f"{where}: no <node>/<job>")
        _check_jobs(args, choice, ctx, where, out)
        return
    if kind == "maintenance" and args and args[-1] in MAINTENANCE_FORMS:
        args = args[:-1]
    last = None
    if kind in ("release", "repoint", "password"):
        if len(args) < 2:
            out.append(f"{where}: takes <apps> and a {'release' if kind == 'release' else 'node'}")
            return
        args, last = args[:-1], args[-1]
    if not args:
        out.append(f"{where}: no application node")
        return
    _check_nodes(args, choice, ctx, where, out)
    if kind in ("repoint", "password"):
        _check_nodes([last], choice, ctx, where, out, scheduler=False)
        for app in args:
            for node in _variants(app, choice):
                if node in ctx.schedulers and ctx.app_database(node)[0] is None:
                    out.append(f"{where}: {node} has no database connection (no {SQL_DRIVER} "
                               "connection its streams or jobs name; spec D792)")
    if kind == "release":
        for release in _variants(last, choice):
            if not RELEASE_RE.match(release):
                out.append(f"{where}: {release} is not a release name")
                continue
            for app in args:
                for node in _variants(app, choice):
                    problem = ctx.release_problem(release, node)
                    if problem:
                        out.append(f"{where}: {problem}")


def _check_nodes(words, choice, ctx, where, out, scheduler=True):
    for word in words:
        for node in _variants(word, choice):
            if node not in ctx.names:
                out.append(f"{where}: {node} is not a node")
            elif scheduler and node not in ctx.schedulers:
                out.append(f"{where}: {node} is not a scheduler node")


def _check_report_on(words, choice, ctx, where, out):
    """`on=` points a job's `connection:`, or a script job's `source`
    (W2 §10.4): refused on a script job without one."""
    for word in words:
        for item in _variants(word, choice):
            node, _, job = item.partition("/")
            entry = next((j for j in ctx.job_entries(node) if j["name"] == job), None)
            if entry is not None and "connections" in entry \
                    and SCRIPT_SOURCE not in model._dict(entry.get("connections")):
                out.append(f"{where}: on=: {item} is a script job without a {SCRIPT_SOURCE} "
                           "connection to point")


def _check_jobs(words, choice, ctx, where, out):
    for word in words:
        for item in _variants(word, choice):
            node, sep, job = item.partition("/")
            if not sep or not job:
                out.append(f"{where}: {item} is not <node>/<job>")
            elif node not in ctx.schedulers:
                out.append(f"{where}: {item}: {node} is not a scheduler node")
            elif job not in ctx.jobs(node):
                out.append(f"{where}: {item}: {job} is not a job of {node}'s jobs.yaml")
