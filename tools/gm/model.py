"""Scenario model: loading and checking a scenario folder.

Loads `scenario.yaml`, `gm/answer-key.yaml`, and every `brick.yaml` and
`fault.yaml` the scenario references (by id and pinned version; the
scenario's own `bricks/` and `faults/` first, then the catalog), and checks
completeness (master spec 6; the scenario-format skill's checklists).

The required keys come from the format skill's templates
(`.claude/skills/scenario-format/templates/`, capture W1-D): a key is
required unless its template line, or a comment line continuing it, says
`# optional`; a commented-out key is not required; an empty list or map is
accepted only where the template's own value is empty or its comment says
"may be []" / "may be {}". The consistency rules of the checklist that a
script can decide are checked here too. Every failure is a missing item,
and all of them are listed, not just the first.
"""

import ast
import datetime
import hashlib
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from tools.gm import fogbank

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = REPO_ROOT / ".claude" / "skills" / "scenario-format" / "templates"

NAME_RE = re.compile(r"^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$")   # Kubernetes-style names
PLACEHOLDER_RE = re.compile(r"<[^<>\n]*[A-Za-z0-9][^<>\n]*>")
WRITE_POLICIES = ("fixable", "report-only", "no-access")
ORIGINS = ("hand-written", "from-brief", "gm-designed")
RESOLUTION_KINDS = ("report", "propose", "fix", "improve", "change")   # v1.2: change (7.1)
FAULT_RESOLUTION_KINDS = ("report", "propose", "fix", "improve")      # a fault's resolutions
CHANGE_RESOLUTION = "change"
MAX_SESSION_MINUTES = 240

# Parameter shapes, mounted companion material, receiving declarations and
# the web front (v0.2's capture W1, items 2 to 6).
SHAPES = ("node-map", "web-routes")
COMMAND_VOCABULARY = ("sh", "cat", "du", "df", "awk", "sed", "grep", "sleep", "perl",
                      "s6-svstat", "s6-setuidgid")
VERSION_PREFIX_RE = re.compile(r"^\d+(\.\d+)*$")
WEB_PATH_RE = re.compile(r"^/([a-z]([a-z0-9-]{0,61}[a-z0-9])?)/$")
ROUTE_TARGET_RE = re.compile(r"^([a-z]([a-z0-9-]{0,61}[a-z0-9])?):(\d+)$")
WEB_FRONT_PORT = 8080

# The `parameter` injection kind (capture W1, item 8): each op and the keys
# it takes; `{NAME}` is replaced by the instance's fault parameter NAME.
PARAMETER_OPS = {"set": ("value",), "remove-entry": ("entry",),
                 "remove-from-entry": ("entry", "item")}
SUBSTITUTION_RE = re.compile(r"\{([^{}]*)\}")
# v0.5 chunk 36 (capture W5, Preflight corrections item 1; spec D459): a
# state fault's script run on another node, `{script: <path>, on:
# <parameter>}`; the `topology` injection kind, an option's absence planted
# by the scenario's topology; a false alarm, an issue covering nothing.
SCRIPT_ITEM_KEYS = ("script", "on")
TOPOLOGY_KIND = "topology"
PROVIDER_KIND = "provider"          # planted by a server's provider: fields (v1.1 master spec 10.3)
DEFAULT_RESERVATION_RATIO = 0.5     # gmctl fit --reservation-ratio's default (v1.1 master spec 6.5)
FALSE_ALARM_RESOLUTION = "report"
REPORT_TOOL_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
# An issue covering only tooling expectations (capture W1, item 10).
EXPECTATION_RESOLUTIONS = ("report", "propose")
EXACT_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")

# Fault parameters reach inject/ and checks/ scripts as FAULT_<NAME>
# (captures W1-D, W3-A): the name upper-cased, `-` replaced by `_`.
FAULT_ENV_PREFIX = "FAULT_"
FAULT_ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

# v0.3's format (master spec 6.1 to 6.4, 6.7; capture W1 of
# specs/versions/v0.3/wave-log.md, items 0 to 4).
SCHEDULER_BRICK = "scheduler"       # a scheduler node: a node whose brick id is this (W1 item 0)
POSTGRES_BRICK = "postgres"         # whose seed postgresql.conf render may fill (v0.4 8.5)
POSTGRESQL_CONF = "postgresql.conf"
DATA_SEED_CHANGE = "data"           # a seed change naming the target node's data.file (v0.4
                                    # master spec 6.3, spec D226): not a seed file of a brick
ROLES = ("bastion", "producer", "queue", "database", "pooler", "transformer", "consumer",
         "monitoring", "backup", "api")   # api: the api brick's (v0.5 capture W1 item 1)
DIFFICULTY_LEVELS = ("easy", "normal", "hard")
SNAPSHOT_METHODS = ("pg_basebackup", "copy", "stop")
AGING_TECHNIQUES = ("real-time",)
MIN_AGING_SECONDS = 8 * 3600        # D150, D157
RETENTION_MARGIN_SECONDS = 4 * 3600  # the game's four hours (master spec 6.1)
RETENTION_FAMILY = "retention"      # a fault about retention (W1 item 2)
HANDOVER_MOMENT_RE = re.compile(r"^handover-([1-9][0-9]*)h$")
HANDOVER_AT_RE = re.compile(r"^([01][0-9]|2[0-3]):00$")
CUSTOMER_TIMEZONE = "{{customer_timezone}}"
# Render passes a node's write policy as GM_WRITE_POLICY and GM_WRITE_OVERRIDES
# (W1 item 5), so no brick parameter may take these names (GM_<NAME>).
RESERVED_PARAMETERS = ("write_policy", "write_overrides", "options", "standby_of")   # node keys
                                    # (options, standby_of: v0.5 capture W1 item 0, spec D350)
SEED_ENTRY_FILE_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
# pg_hba methods admitting the GM check role (W1 item 8, D164), and those
# admitting pg_basebackup's replication connection as postgres (7.3).
HBA_PASSWORD_METHODS = ("scram-sha-256", "md5", "password", "trust")
HBA_REPLICATION_METHODS = ("peer", "trust")

# v0.4: purposes, domains, governance (master spec 6.1, 6.7 to 6.9, 11;
# capture W1 of specs/versions/v0.4/wave-log.md, items 0 to 6).
PURPOSE_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")       # purpose and domain ids (W1 item 0)
PURPOSE_PARTS = ("source", "target", "runner", "consumer", "receiver", "api", "partner")
DATABASE_PARTS = ("source", "target")
PART_ROLES = {"runner": "transformer", "consumer": "consumer", "receiver": "producer",
              "api": "api"}           # partner: a third party's node, any role (v0.5 W1 item 1)
# v0.5 chunk 32b (capture W4 item 0, spec D431): more database parts
# source_<w> and more runners runner_<w>, each checked as its base part.
EXTRA_PARTS = ("source", "runner")
EXTRA_PART_RE = re.compile(r"^(source|runner)_([a-z][a-z0-9]*)$")
RUNNER_PART = "runner"
PG_CRON_METHOD = "pg_cron"          # a job run by pg_cron in the database part it names
PURPOSE_KINDS = ("pulled", "transformed-in-place", "pushed", "pushed-obligation", "round-trip")
JOB_METHODS = ("sql", "script", "foreign-tables", "procedure", "pg_cron", "cron-daemon")
TRACE_KINDS = ("outbox-rows", "published-results", "run-ledger", "definitions")
# One or two capitals, then digits (v0.4's R1, v0.5's LO1 and EX5; spec D438).
INVARIANT_ID_RE = re.compile(r"^[A-Z]{1,2}[0-9]+$")
JUDGES = ("runs", "triggers")
CLASSES = ("personal", "customer-linked", "internal")
UNRESTRICTED_CLASS = "internal"     # a class with no entry in governance: reads as locations: any
SQL_NAME_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
RECEIVER_LABEL_RE = re.compile(r"^[a-z][a-z0-9-]*$")
PART_TABLE_RE = re.compile(r"^([a-z]+(?:_[a-z][a-z0-9]*)?):"
                           r"([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)$")
POLICY_SEED_FILE = "data-policy.md"   # the bastion's optional starter-pack seed file (D221, D223)
FRAGMENT_FILES = ("queries.yaml", "schedule.yaml", "jobs.yaml")
FRAGMENT_FOLDERS = ("builders", "scripts")
SCHEDULE_FRAGMENT_KEYS = ("connections", "streams", "shapes")
# The domain format, v0.5 (master spec 6.1, 8.2 to 8.4; W1 item 7).
_SQL_NAME = r"[a-z_][a-z0-9_]*"
# A scenario's copy of a classification: <database>.<table>.<column>, or
# <database>.<schema>.<table>.<column> outside public (W1 item 7).
SCENARIO_CLASSIFICATION_KEY_RE = re.compile(rf"^{_SQL_NAME}(\.{_SQL_NAME}){{2,3}}$")
# A domain's: <table>.<column>, or <schema>.<table>.<column>, never the database.
DOMAIN_CLASSIFICATION_KEY_RE = re.compile(rf"^{_SQL_NAME}(\.{_SQL_NAME}){{1,2}}$")
DOMAIN_TABLE_RE = re.compile(rf"^{_SQL_NAME}(\.{_SQL_NAME})?$")
DOMAIN_PART_KEYS = ("lands_with", "databases", "derive")
RESERVED_PRODUCER_FOLDERS = ("api", "partners", "public")   # never a node's name (D344)
API_FRAGMENT_FILES = ("api.yaml",)
API_FRAGMENT_FOLDERS = ("routes", "db")
API_YAML_KEYS = ("endpoints", "connections")
ENDPOINT_KEYS = ("hosts", "credentials")
ENDPOINT_RE = re.compile(r"^[a-z][a-z0-9_]*$")              # a Python module's (W1 item 0)
HTTP_CONNECTION_KEYS = ("credential", "timeout")            # W1 item 3, beside CONNECTION_KEYS
SCALE_AXES = ("population", "history", "throughput")
TAGS_MATURITY = ("homebrewed", "managed", "industrial")
TAGS_REACH = ("local", "regional", "national", "global")
TAGS_TRAITS = ("regulated", "multi-site", "24/7", "seasonal")
RETENTION_ENDS = ("erased", "anonymised")
_CREATE_TABLE_RE = re.compile(
    rf"^[ \t]*CREATE[ \t]+(?:UNLOGGED[ \t]+)?TABLE[ \t]+(?:IF[ \t]+NOT[ \t]+EXISTS[ \t]+)?"
    rf"({_SQL_NAME}(?:\.{_SQL_NAME})?)\b(?![ \t]*\.)([^\n]*)", re.IGNORECASE | re.MULTILINE)
_PARTITION_OF_RE = re.compile(r"^\s*PARTITION\s+OF\b", re.IGNORECASE)
# What a data file creates (W1 item 0): statements at the start of a line,
# keywords in any case, names unquoted; a line starting with -- is skipped.
_CREATE_NAME_RE = re.compile(
    r"^\s*(?i:create\s+(database|role|user))\s+([a-z_][a-z0-9_]*)(?![A-Za-z0-9_$\"])")
_CREATE_PG_CRON_RE = re.compile(
    r"^\s*(?i:create\s+extension\s+(?:if\s+not\s+exists\s+)?)pg_cron(?![A-Za-z0-9_$\"])")
# A created role's LOGIN or NOLOGIN, in the statement's text up to its `;`
# (string literals and `--` comments removed).
_LOGIN_RE = re.compile(r"(?<![A-Za-z0-9_$])(no)?login(?![A-Za-z0-9_$])", re.IGNORECASE)
_SQL_LITERAL_RE = re.compile(r"'(?:[^']|'')*'")
# A password of the role's own in that text (a literal; PASSWORD NULL sets none).
_OWN_PASSWORD_RE = re.compile(r"(?<![A-Za-z0-9_$])password\s*''", re.IGNORECASE)


def fault_env_name(param_name):
    """`FAULT_<NAME>` for a fault parameter, or None when the upper-cased
    name, `-` replaced by `_`, is not `[A-Z][A-Z0-9_]*` (capture W3-A)."""
    name = str(param_name).upper().replace("-", "_")
    return FAULT_ENV_PREFIX + name if FAULT_ENV_NAME_RE.match(name) else None


def _check_param_value(value, where, label, out):
    if isinstance(value, (list, dict)):
        out.append(f"{label}: {where}: a list or map cannot be passed to a script; "
                   "use a scalar")


class GmError(Exception):
    """A refusal or failure that gmctl reports to the GM (exit status 1)."""


class IncompleteScenario(GmError):
    """The scenario, or a brick or fault it references, misses items."""

    def __init__(self, scenario_dir, missing):
        self.scenario_dir = Path(scenario_dir)
        self.missing = list(missing)
        super().__init__(
            f"scenario {self.scenario_dir} is incomplete: "
            f"{len(self.missing)} missing item(s)")

    def report(self):
        return "\n".join([str(self)] + [f"  - {item}" for item in self.missing])


# --- Template schema -----------------------------------------------------

@dataclass
class Field:
    name: str
    optional: bool = False
    allow_empty: bool = False
    allow_null: bool = False
    child: object = None            # MapSchema, ListSchema, or None (scalar or free-form)


@dataclass
class MapSchema:
    fields: dict = field(default_factory=dict)
    free: Field = None              # template keys written as <placeholder>: any key


@dataclass
class ListSchema:
    item: object = None             # MapSchema for a list of mappings, else None


# Keys whose shape the template states in a comment, checked by code instead.
# (queries, pool, shapes: the scheduler's files, whose forms vary per entry.)
_CHECKED_BY_CODE = {"envelope", "queries", "pool", "shapes"}


def _inline_comment(line):
    """The comment ending a template line, if any. A quote opens a quoted
    scalar only where a scalar starts (after a mapping colon, an indicator
    or blanks); elsewhere, as in `<the shop's database>`, it is a plain
    character."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"" and line[:i].rstrip()[-1:] in ("", ":", "[", "{", ",", "-", "?"):
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[i + 1:].strip()
    return None


def _comments(key_node, lines):
    """The key line's inline comment, and the comment lines continuing it."""
    row, col = key_node.start_mark.line, key_node.start_mark.column
    pieces = []
    inline = _inline_comment(lines[row])
    if inline is not None:
        pieces.append(inline)
    for line in lines[row + 1:]:
        stripped = line.lstrip()
        if not stripped.startswith("#") or len(line) - len(stripped) <= col:
            break
        pieces.append(stripped[1:].strip())
    return pieces


def _build(node, lines):
    if isinstance(node, yaml.MappingNode):
        schema = MapSchema()
        for key_node, value_node in node.value:
            name = key_node.value
            comments = _comments(key_node, lines)
            text = " ".join(comments)
            empty_value = isinstance(value_node, (yaml.MappingNode, yaml.SequenceNode)) \
                and not value_node.value
            f = Field(
                name=name,
                optional=any(c.startswith("optional") for c in comments),
                allow_empty=empty_value or bool(
                    re.search(r"may be `?(\[\]|\{\})`?|may be empty", text)),
                allow_null=isinstance(value_node, yaml.ScalarNode)
                and "null" in value_node.value,
                child=None if name in _CHECKED_BY_CODE else _build(value_node, lines),
            )
            if PLACEHOLDER_RE.fullmatch(name.strip()):
                f.optional = True
                schema.free = f
            else:
                schema.fields[name] = f
        return schema
    if isinstance(node, yaml.SequenceNode):
        first = node.value[0] if node.value else None
        return ListSchema(item=_build(first, lines)
                          if isinstance(first, yaml.MappingNode) else None)
    return None


@lru_cache(maxsize=None)
def template_schema(template_name, templates_dir=TEMPLATES_DIR):
    """The required-key schema of one of the format skill's templates."""
    text = (Path(templates_dir) / template_name).read_text(encoding="utf-8")
    return _build(yaml.compose(text), text.splitlines())


def _item_label(item, index):
    if isinstance(item, dict):
        for key in ("name", "id", "setting", "instance", "key", "issue", "engine"):
            if isinstance(item.get(key), (str, int)):
                return str(item[key])
    return str(index)


def _join(path, name):
    return f"{path}.{name}" if path else str(name)


def check_against_schema(value, schema, label, path="", out=None):
    """Missing items of `value` against a template schema."""
    out = [] if out is None else out
    if isinstance(schema, MapSchema):
        if not isinstance(value, dict):
            out.append(f"{label}: {path or 'top level'}: not a mapping")
            return out
        for name, f in schema.fields.items():
            p = _join(path, name)
            if name not in value:
                if not f.optional:
                    out.append(f"{label}: {p}: missing")
                continue
            _check_value(value[name], f, label, p, out)
        if schema.free is not None:
            for key, item in value.items():
                if key not in schema.fields:
                    _check_value(item, schema.free, label, _join(path, key), out)
    elif isinstance(schema, ListSchema):
        if not isinstance(value, list):
            out.append(f"{label}: {path}: not a list")
            return out
        if schema.item is not None:
            for i, item in enumerate(value):
                check_against_schema(item, schema.item, label,
                                     f"{path}[{_item_label(item, i)}]", out)
    return out


def _check_value(value, f, label, path, out):
    if value is None:
        if not f.allow_null:
            out.append(f"{label}: {path}: empty")
        return
    if isinstance(value, (list, dict)) and not value and not f.allow_empty:
        out.append(f"{label}: {path}: empty")
        return
    if f.child is not None:
        check_against_schema(value, f.child, label, path, out)


def placeholders(value, label, path="", out=None):
    """Every `<placeholder>` left in keys or string values."""
    out = [] if out is None else out
    if isinstance(value, dict):
        for key, item in value.items():
            p = _join(path, key)
            if isinstance(key, str) and PLACEHOLDER_RE.search(key):
                out.append(f"{label}: {p}: placeholder key left")
            placeholders(item, label, p, out)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            placeholders(item, label, f"{path}[{_item_label(item, i)}]", out)
    elif isinstance(value, str):
        m = PLACEHOLDER_RE.search(value)
        if m:
            out.append(f"{label}: {path or 'top level'}: placeholder {m.group(0)} left")
    return out


# --- Units ---------------------------------------------------------------

_SIZE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([kKmMgGtT])?([iI])?([bB])?\s*$")
_SIZE_UNITS = {None: 1, "k": 1024, "m": 1024 ** 2, "g": 1024 ** 3, "t": 1024 ** 4}


def parse_size(value):
    """Bytes in a memory or disk size (`512M`, `1G`, `1.5G`, `256MB`, 1024)."""
    if isinstance(value, bool):
        raise ValueError(f"not a size: {value!r}")
    if isinstance(value, int):
        return value
    m = _SIZE_RE.match(str(value))
    if not m or (m.group(2) is None and (m.group(3) or m.group(4))):
        raise ValueError(f"not a size: {value!r}")
    unit = m.group(2).lower() if m.group(2) else None
    return int(float(m.group(1)) * _SIZE_UNITS[unit])


def parse_cpu(value):
    """A CPU count (0.5, "2")."""
    if isinstance(value, bool):
        raise ValueError(f"not a CPU count: {value!r}")
    try:
        cpu = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"not a CPU count: {value!r}") from None
    if cpu <= 0:
        raise ValueError(f"not a CPU count: {value!r}")
    return cpu


_DURATION_RE = re.compile(r"^([0-9]+)([smhd])$")
_DURATION_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def parse_duration(value):
    """Seconds in a duration `<integer><s|m|h|d>` (`16h`, `30m`, `0m`;
    capture W1 of v0.3, item 0)."""
    m = _DURATION_RE.match(value) if isinstance(value, str) else None
    if m is None:
        raise ValueError(f"{value!r} is not a duration (<integer><s|m|h|d>: 30m, 16h, 2d, 0m)")
    return int(m.group(1)) * _DURATION_UNITS[m.group(2)]


_PROM_DURATION_RE = re.compile(r"^(?:([0-9]+)y)?(?:([0-9]+)w)?(?:([0-9]+)d)?(?:([0-9]+)h)?"
                               r"(?:([0-9]+)m)?(?:([0-9]+)s)?(?:([0-9]+)ms)?$")
_PROM_DURATION_UNITS = (365 * 86400, 7 * 86400, 86400, 3600, 60, 1, 0.001)


def parse_prometheus_duration(value):
    """Seconds in a Prometheus duration (`1d`, `12h`, `1h30m`, `2w`)."""
    m = _PROM_DURATION_RE.match(value) if isinstance(value, str) and value else None
    if m is None:
        raise ValueError(f"{value!r} is not a Prometheus duration (1d, 12h, 1h30m)")
    return sum(int(n) * unit for n, unit in zip(m.groups(), _PROM_DURATION_UNITS) if n)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def format_size(nbytes):
    for unit, factor in (("G", 1024 ** 3), ("M", 1024 ** 2), ("K", 1024)):
        if nbytes >= factor:
            return f"{nbytes / factor:.2f}".rstrip("0").rstrip(".") + unit
    return f"{nbytes}B"


_PG_MEMORY = {"B": 1, "kB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}
_PG_TIME = {"us": 1e-6, "ms": 1e-3, "s": 1, "min": 60, "h": 3600, "d": 86400}
_PG_TRUE = {"on", "true", "yes"}
_PG_FALSE = {"off", "false", "no"}


def pg_value(value):
    """A PostgreSQL setting value as (kind, comparable): kind is num, memory,
    time or text. YAML booleans read as on/off."""
    if isinstance(value, bool):
        return ("text", "on" if value else "off")
    if isinstance(value, (int, float)):
        return ("num", float(value))
    text = str(value).strip().strip("'\"").strip()
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([A-Za-z]+)?", text)
    if m:
        number, unit = float(m.group(1)), m.group(2)
        if unit is None:
            return ("num", number)
        if unit in _PG_MEMORY:
            return ("memory", number * _PG_MEMORY[unit])
        if unit in _PG_TIME:
            return ("time", number * _PG_TIME[unit])
    lowered = text.lower()
    if lowered in _PG_TRUE:
        return ("text", "on")
    if lowered in _PG_FALSE:
        return ("text", "off")
    return ("text", lowered)


def pg_equal(a, b):
    return pg_value(a) == pg_value(b)


def pg_compare(a, b):
    """-1, 0 or 1; ValueError when the two values cannot be ordered."""
    (ka, va), (kb, vb) = pg_value(a), pg_value(b)
    if ka != kb or ka == "text":
        raise ValueError(f"cannot compare {a!r} with {b!r}")
    return (va > vb) - (va < vb)


def pg_less(a, b):
    return pg_compare(a, b) < 0


def parse_mode(value):
    """A quoted octal mode string ("0400"), parsed in base 8 (capture W1-D)."""
    if not isinstance(value, str) or not re.fullmatch(r"0?[0-7]{3,4}", value):
        raise ValueError(f"mode {value!r} is not a quoted octal string")
    return int(value, 8)


def read_conf_settings(text):
    """`name = value` settings of a postgresql.conf-style file; last one wins."""
    settings = {}
    for line in text.splitlines():
        comment = _conf_comment_start(line)
        line = (line if comment is None else line[:comment]).strip()
        m = re.match(r"([A-Za-z_][\w.]*)\s*(?:=\s*|\s+)(.*)$", line)
        if m:
            settings[m.group(1).lower()] = m.group(2).strip()
    return settings


def _conf_comment_start(line):
    quoted = False
    for i, ch in enumerate(line):
        if ch == "'":
            quoted = not quoted
        elif ch == "#" and not quoted:
            return i
    return None


# --- Definitions and the scenario ------------------------------------------

@dataclass
class Definition:
    """A brick or fault definition, as found."""
    kind: str                       # brick | fault
    id: str
    version: str
    dir: Path
    data: dict
    source: str                     # scenario | catalog
    engine: str = None              # a brick's: the node's engine, the default filled in (capture W1 §1.2)
    pair: str = None                # a brick's: the pair pin's second engine

    @property
    def file(self):
        return self.dir / f"{self.kind}.yaml"

    @property
    def engine_entry(self):
        """The `engines:` entry of `engine`; None for a brick without engines:
        or a fault (capture W1 §1.2)."""
        if self.kind != "brick" or self.engine is None:
            return None
        return brick_engines(self.data).get(self.engine)


# --- Engines (v1.2 master spec 5.2 to 5.4; capture W1 §1) ------------------

ENGINE_STATUSES = ("current", "supported", "legacy", "retired")
ENGINE_SOURCE_KINDS = ("pgdg", "pgdg-archive")
ENGINE_ID_RE = re.compile(r"^\d+(\.\d+)*$")
ENGINE_COMPARISON_RE = re.compile(r"^\s*(>=|<=|==|>|<)\s*(\d+(?:\.\d+)*)\s*$")
ENGINE_BUILD_ARG_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
ENGINE_RESERVED_BUILD_ARGS = ("ENGINE", "ENGINE_SOURCE")   # the build's own (capture W1 §2.2)
PAIR_BUILD_ARG = "PAIR"             # a pair's build arguments: PAIR, PAIR_SOURCE, PAIR_<NAME>
                                    #   (capture W3 §14.1)
IMAGE_SUFFIX_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")
ENGINE_TOKEN = "{engine}"           # a volume path's token for the node's engine (capture W1 §2.3)


def engine_id(value):
    """An engine id as a string (`13` read as "13", `9.6` as "9.6"), or None
    when the value is not a dotted number (capture W1 §1.1)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        value = str(value)
    return value if isinstance(value, str) and ENGINE_ID_RE.match(value) else None


def engine_key(engine):
    """An engine id as a version tuple: "9.6" < "13"."""
    return tuple(int(part) for part in str(engine).split("."))


def has_engines(brick_data):
    """Whether a brick declares `engines:` (master spec 5.2)."""
    return isinstance(_dict(brick_data).get("engines"), list)


def brick_engines(brick_data):
    """A brick's `engines:` entries by engine id, in the brick's order; {}
    for a brick without engines: (its one engine is implicit)."""
    entries = _dict(brick_data).get("engines")
    out = {}
    for entry in entries if isinstance(entries, list) else []:
        eid = engine_id(_dict(entry).get("engine"))
        if eid is not None and eid not in out:
            out[eid] = entry
    return out


def default_engine(brick_data):
    """A brick's default engine: technology.default_engine with engines:,
    else its implicit engine, str(technology.version) (spec D774)."""
    technology = _dict(_dict(brick_data).get("technology"))
    if has_engines(brick_data):
        return engine_id(technology.get("default_engine"))
    version = technology.get("version")
    return engine_id(version) or (str(version) if isinstance(version, str) else None)


def brick_pin(definition):
    """A node's brick pin as recorded: {id, version, engine}, plus pair when
    set (capture W1 §1.2, §1.3)."""
    pin = {"id": definition.id, "version": definition.version, "engine": definition.engine}
    if definition.pair is not None:
        pin["pair"] = definition.pair
    return pin


def engine_range_problem(spec):
    """Why an engine range (a list of engine ids, or comparisons joined by
    commas: ">=15", ">=13,<17") is not one, or None (capture W1 §1.2)."""
    if isinstance(spec, list):
        if not spec:
            return "an empty list (leave engines: out for every engine)"
        bad = [e for e in spec if engine_id(e) is None]
        if bad:
            return f"{bad[0]!r} is not an engine id (a dotted number, \"13\")"
        return None
    if not isinstance(spec, str):
        return (f"{spec!r} is neither a list of engines nor a range string (\">=15\", "
                "\">=13,<17\")")
    for part in spec.split(","):
        if not ENGINE_COMPARISON_RE.match(part):
            return (f"{spec!r}: {part.strip()!r} is not a comparison (>=, >, <=, < or == and an "
                    "engine, \">=15\")")
    return None


_ENGINE_OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b,
               "<=": lambda a, b: a <= b, "<": lambda a, b: a < b,
               "==": lambda a, b: a == b}


def engine_in_range(engine, spec):
    """Whether an engine is in a range (absent: every engine); the one test
    for a fault's applies_to.bricks[].engines, a domain's engines: and the
    catalogue (capture W1 §1.2). A malformed range holds no engine."""
    if spec is None:
        return True
    eid = engine_id(engine)
    if eid is None or engine_range_problem(spec) is not None:
        return False
    if isinstance(spec, list):
        return eid in {engine_id(e) for e in spec}
    for part in spec.split(","):
        op, bound = ENGINE_COMPARISON_RE.match(part).groups()
        if not _ENGINE_OPS[op](engine_key(eid), engine_key(bound)):
            return False
    return True


# --- Images (v1.2 master spec 5.3; capture W1 §2.1, §2.2) -------------------

def image_repository(image):
    """An image reference up to its tag's `:` (the registry's port kept)."""
    head, _, last = str(image).rpartition("/")
    return f"{head}/{last.split(':', 1)[0]}" if head else last.split(":", 1)[0]


def image_tag(image):
    """An image reference's tag, or None when it has none."""
    last = str(image).rpartition("/")[2]
    return last.split(":", 1)[1] if ":" in last else None


def _image_suffix(definition):
    suffix = _dict(definition.engine_entry).get("image_suffix")
    if not isinstance(suffix, str) or not suffix:
        raise GmError(f"brick {definition.id} {definition.version}: engine {definition.engine} "
                      "has no image_suffix: no image tag for it")
    return suffix


def _current_pin(definition):
    """Whether the pin is a brick without engines: or its current engine
    alone: its image keeps brick.yaml's `image`."""
    return not has_engines(definition.data) or (
        definition.pair is None and definition.engine == default_engine(definition.data))


def image_key(definition):
    """The one image of a node's pin (capture W1 §2.1): a brick without
    engines:, and the current engine, keep brick.yaml's `image`; another
    engine is `<repository>:<version>-<image_suffix>`; a pair adds
    `-<pair>`."""
    image = str(definition.data["image"])
    if _current_pin(definition):
        return image
    key = f"{image_repository(image)}:{definition.version}-{_image_suffix(definition)}"
    return key if definition.pair is None else f"{key}-{definition.pair}"


def image_tags(definition):
    """Every tag the pin's build gives its image: the key, and the current
    engine's suffixed tag beside its bare one (capture W1 §2.2)."""
    key = image_key(definition)
    if not has_engines(definition.data) or not _current_pin(definition):
        return [key]
    return [key, f"{image_repository(key)}:{definition.version}-{_image_suffix(definition)}"]


def image_build_args(definition):
    """`[(name, value)]`, the pin's build arguments (capture W1 §2.2):
    ENGINE, ENGINE_SOURCE, then the entry's source.packages in key order;
    none for a brick without engines:, which builds as before. A pair adds
    PAIR, PAIR_SOURCE and the pair entry's source.packages as PAIR_<NAME>,
    in key order (capture W3 §14.1)."""
    entry = definition.engine_entry
    if entry is None:
        return []
    source = _dict(entry.get("source"))
    packages = _dict(source.get("packages"))
    args = ([("ENGINE", definition.engine), ("ENGINE_SOURCE", str(source.get("kind")))]
            + [(name, str(packages[name])) for name in sorted(packages)])
    if definition.pair is None:
        return args
    pair_source = _dict(_dict(brick_engines(definition.data).get(definition.pair)).get("source"))
    pair_packages = _dict(pair_source.get("packages"))
    return (args + [(PAIR_BUILD_ARG, definition.pair),
                    (f"{PAIR_BUILD_ARG}_SOURCE", str(pair_source.get("kind")))]
            + [(f"{PAIR_BUILD_ARG}_{name}", str(pair_packages[name]))
               for name in sorted(pair_packages)])


def image_dockerfile(definition):
    """The engine's build overlay (`build.dockerfile`, a path in the brick
    folder), or None: the brick's own Dockerfile."""
    dockerfile = _dict(_dict(definition.engine_entry).get("build")).get("dockerfile")
    return Path(definition.dir) / dockerfile if isinstance(dockerfile, str) else None


@dataclass
class Scenario:
    dir: Path
    data: dict
    answer_key: dict
    bricks: dict                    # node name -> Definition
    faults: dict                    # fault instance id -> Definition

    @property
    def id(self):
        return self.data["id"]

    @property
    def nodes(self):
        return self.data["nodes"]

    def node(self, name):
        for node in self.nodes:
            if node["name"] == name:
                return node
        raise KeyError(name)


class _StrictLoader(yaml.SafeLoader):
    """PyYAML's safe loader refusing a duplicate mapping key, which PyYAML
    otherwise resolves silently to the last (v0.5 master spec 8.4; W1 item 7:
    compose's inputs, merge.yaml, composition.yaml and every file
    check_domain_dir reads; v0.4's released scenario files load as before)."""


def _construct_strict_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    seen = {}
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            first = seen.get(key)
        except TypeError:
            continue                         # an unhashable key: the base constructor refuses it
        if first is not None:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping", node.start_mark,
                f"found duplicate key {key!r} (first on line {first + 1})", key_node.start_mark)
        seen[key] = key_node.start_mark.line
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


_StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
                              _construct_strict_mapping)


def strict_load(text):
    """YAML text loaded as safe_load does, refusing a duplicate key (yaml.YAMLError)."""
    return yaml.load(text, Loader=_StrictLoader)


def _load_yaml(path, label, out, strict=False):
    try:
        with open(path, encoding="utf-8") as fh:
            return strict_load(fh) if strict else yaml.safe_load(fh)
    except FileNotFoundError:
        out.append(f"{label}: missing file")
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        detail = " ".join(str(exc).split())
        out.append(f"{label}: cannot be read: {detail}")
    return None


def _rel(path, *bases):
    path = Path(path)
    for base in bases:
        try:
            return str(path.relative_to(base))
        except ValueError:
            continue
    return str(path)


def _inside(base, relpath):
    """`base / relpath` if it stays inside `base`, else None."""
    if not isinstance(relpath, str) or not relpath:
        return None
    path = (base / relpath).resolve()
    try:
        path.relative_to(base.resolve())
    except ValueError:
        return None
    return path


def _check_modes(entries, label, key, out):
    for i, entry in enumerate(entries or []):
        if isinstance(entry, dict) and "mode" in entry:
            try:
                parse_mode(entry["mode"])
            except ValueError as exc:
                out.append(f"{label}: {key}[{_item_label(entry, i)}].mode: {exc}")


def check_brick_dir(brick_dir, label_base=None):
    """Missing items of a brick folder (format skill, "Brick")."""
    brick_dir = Path(brick_dir)
    base = Path(label_base) if label_base else brick_dir.parent.parent
    label = _rel(brick_dir / "brick.yaml", base)
    out = []
    data = _load_yaml(brick_dir / "brick.yaml", label, out)
    if data is None:
        return out
    check_against_schema(data, template_schema("brick.yaml"), label, out=out)
    placeholders(data, label, out=out)
    if not isinstance(data, dict):
        return out
    for rel in ("Dockerfile", "docs/player.md", "docs/gm.md"):
        if not (brick_dir / rel).is_file():
            out.append(f"{_rel(brick_dir / rel, base)}: missing file")
    if not (brick_dir / "validator").is_dir():
        out.append(f"{_rel(brick_dir / 'validator', base)}/: missing folder")
    if data.get("companion") and not (brick_dir / "companion").is_dir():
        out.append(f"{_rel(brick_dir / 'companion', base)}/: missing folder "
                   "(brick.yaml sets companion)")
    if data.get("id") != brick_dir.name:
        out.append(f"{label}: id: {data.get('id')} is not the folder name {brick_dir.name}")
    image = str(data.get("image", ""))
    first = image.split("/", 1)[0]
    if "/" not in image or not ("." in first or ":" in first or first == "localhost"):
        out.append(f"{label}: image: {image} is not registry-qualified")
    elif image_tag(image) != str(data.get("version")):
        out.append(f"{label}: image: {image}'s tag is not the brick's version "
                   f"{data.get('version')} (capture W1 §2.1)")
    _check_modes(data.get("secrets"), label, "secrets", out)
    _check_modes(data.get("protected_configs"), label, "protected_configs", out)
    if not isinstance(data.get("stateful"), bool):
        out.append(f"{label}: stateful: not a boolean")
    _check_resources(data.get("footprint"), "footprint", out, label)
    params = data.get("parameters")
    for pname, spec in params.items() if isinstance(params, dict) else ():
        if isinstance(spec, dict) and "shape" in spec and spec["shape"] not in SHAPES:
            out.append(f"{label}: parameters.{pname}.shape: {spec['shape']} is not "
                       f"{' or '.join(SHAPES)}")
    provides = _dict(data.get("interfaces")).get("provides")
    for i, iface in enumerate(provides if isinstance(provides, list) else []):
        if isinstance(iface, dict) and "web_path" in iface \
                and not WEB_PATH_RE.match(str(iface["web_path"])):
            out.append(f"{label}: interfaces.provides[{_item_label(iface, i)}].web_path: "
                       f"{iface['web_path']} is not /<route>/ (one lowercase name between "
                       "slashes)")
    _check_mounted(data, brick_dir, base, label, out)
    _check_receives(data.get("receives"), label, out)
    _check_brick_v03(data, label, out)
    _check_brick_base(data, label, out)
    _check_brick_engines(data, brick_dir, base, label, out)
    return out


def _path_problem(path):
    """Why an in-container path is not absolute, whitespace-free and without a
    trailing / (capture W1 of v0.3, item 0), or None."""
    if not isinstance(path, str) or not path.startswith("/"):
        return f"{path!r} is not an absolute path"
    if re.search(r"\s", path):
        return f"{path!r} contains whitespace"
    if len(path) > 1 and path.endswith("/"):
        return f"{path} ends with /"
    return None


def _check_brick_v03(data, label, out):
    """v0.3's brick keys (master spec 6.4; capture W1 of v0.3, items 3 and 5):
    the roles list, the growth per hour, writable_paths, seed.paths and
    seed.modes, only_with_role, report_tools, snapshot, reserved parameters;
    v1.1 (capture W2 §8, spec D688): only_with_provider_kind a kind of
    server."""
    roles = data.get("roles")
    for role in roles if isinstance(roles, list) else []:
        if role not in ROLES:
            out.append(f"{label}: roles: {role} is not in the roles list ({' '.join(ROLES)}; "
                       "master spec 6.4)")
    growth = _dict(data.get("footprint")).get("disk_growth_per_hour")
    if growth is not None:
        try:
            parse_size(growth)
        except ValueError as exc:
            out.append(f"{label}: footprint.disk_growth_per_hour: {exc}")
    writable = data.get("writable_paths")
    for path in writable if isinstance(writable, list) else []:
        problem = _path_problem(path)
        if problem:
            out.append(f"{label}: writable_paths: {problem}")
    for pname in _dict(data.get("parameters")):
        if pname in RESERVED_PARAMETERS:
            out.append(f"{label}: parameters.{pname}: a reserved name: render passes the node's "
                       "write policy and overrides as GM_WRITE_POLICY and GM_WRITE_OVERRIDES")
    seed = _dict(data.get("seed"))
    files = [f for f in seed.get("files") or [] if isinstance(f, str)] \
        if isinstance(seed.get("files"), list) else []
    paths = seed.get("paths")
    if isinstance(paths, dict):
        for fname in files:
            if fname not in paths:
                out.append(f"{label}: seed.paths: no entry for the seed file {fname}")
        for fname, path in paths.items():
            if fname not in files:
                out.append(f"{label}: seed.paths.{fname}: not a seed file of the brick "
                           "(seed.files)")
            problem = _path_problem(path)
            if problem:
                out.append(f"{label}: seed.paths.{fname}: {problem}")
    modes = seed.get("modes")
    for fname, mode in modes.items() if isinstance(modes, dict) else ():
        if fname not in files:
            out.append(f"{label}: seed.modes.{fname}: not a seed file of the brick (seed.files)")
        try:
            parse_mode(mode)
        except ValueError as exc:
            out.append(f"{label}: seed.modes.{fname}: {exc}")
    optional = seed.get("optional")
    for fname in optional if isinstance(optional, list) else []:
        if is_seed_folder_entry(fname):
            out.append(f"{label}: seed.optional: {fname} is a directory entry, optional already "
                       "(v0.4 capture W1 item 4); seed.optional lists plain entries only")
        elif fname not in files:
            out.append(f"{label}: seed.optional: {fname} is not a seed file of the brick "
                       "(seed.files)")
    secrets = data.get("secrets")
    for i, secret in enumerate(secrets if isinstance(secrets, list) else []):
        role = _dict(secret).get("only_with_role")
        if role is not None and role not in ROLES:
            out.append(f"{label}: secrets[{_item_label(secret, i)}].only_with_role: {role} is not "
                       f"in the roles list ({' '.join(ROLES)})")
        kind = _dict(secret).get("only_with_provider_kind")
        if kind is not None and kind not in PROVIDER_KINDS:
            out.append(f"{label}: secrets[{_item_label(secret, i)}].only_with_provider_kind: "
                       f"{kind} is not a kind of server ({', '.join(PROVIDER_KINDS)})")
    tools = data.get("report_tools")
    if "report_tools" in data and not isinstance(tools, list):
        out.append(f"{label}: report_tools: not a list")
    for tool in tools if isinstance(tools, list) else []:
        if not (isinstance(tool, str) and REPORT_TOOL_RE.match(tool)):
            out.append(f"{label}: report_tools: {tool!r} is not a tool name in lowercase "
                       "(pgbadger)")
    if "snapshot" in data:
        _check_snapshot(data, label, out)


def _check_snapshot(data, label, out):
    """`snapshot:` (master spec 6.4, 7.3 "Snapshot"; W1 item 3, D167): every
    volume but the one at /run, once, by pg_basebackup, copy or stop; at most
    one pg_basebackup volume. Whether the brick ships gm-snapshot-db is its
    stack test's, not the loader's."""
    snapshot = data.get("snapshot")
    if not isinstance(snapshot, dict) or not snapshot:
        out.append(f"{label}: snapshot: not a map of volume name -> "
                   f"{' | '.join(SNAPSHOT_METHODS)}")
        return
    volumes = {v.get("name"): v.get("path") for v in data.get("volumes") or []
               if isinstance(v, dict)} if isinstance(data.get("volumes"), list) else {}
    for volume, method in snapshot.items():
        if volume not in volumes:
            out.append(f"{label}: snapshot.{volume}: not a volume of the brick")
        elif volumes[volume] == "/run":
            out.append(f"{label}: snapshot.{volume}: the volume at /run is never copied (emptied "
                       "at every start; master spec 6.4)")
        if method not in SNAPSHOT_METHODS:
            out.append(f"{label}: snapshot.{volume}: {method} is not one of "
                       f"{', '.join(SNAPSHOT_METHODS)}")
    for volume, path in volumes.items():
        if path != "/run" and volume not in snapshot:
            out.append(f"{label}: snapshot: volume {volume} is not named (snapshot names every "
                       "volume but the one at /run)")
    online = [str(v) for v, m in snapshot.items() if m == "pg_basebackup"]
    if len(online) > 1:
        out.append(f"{label}: snapshot: {', '.join(online)}: at most one pg_basebackup volume "
                   "per brick")


def _version_prefix_problem(value):
    if not isinstance(value, str):
        return f"{value!r} is not a quoted version string"
    if not VERSION_PREFIX_RE.match(value):
        return f"{value} is not a version (digits and dots)"
    return None


def _unknown_commands(commands):
    return [c for c in commands if c not in COMMAND_VOCABULARY] \
        if isinstance(commands, list) else []


def _check_read_only_mode(entry, p, label, out):
    if not isinstance(entry, dict) or "mode" not in entry:
        return
    try:
        mode = parse_mode(entry["mode"])
    except ValueError as exc:
        out.append(f"{label}: {p}.mode: {exc}")
        return
    if mode & 0o222:
        out.append(f"{label}: {p}.mode: {entry['mode']} has a write bit (mounted material "
                   "is read-only)")


def _check_target(entry, p, label, out):
    if isinstance(entry, dict) and "target" in entry \
            and not (isinstance(entry["target"], str) and entry["target"].startswith("/")):
        out.append(f"{label}: {p}.target: {entry['target']} is not an absolute path")


def mounted_items(brick_data):
    """The brick's `companion.mounted` items (mappings only)."""
    companion = brick_data.get("companion")
    mounted = companion.get("mounted") if isinstance(companion, dict) else None
    return [m for m in mounted or [] if isinstance(m, dict)] \
        if isinstance(mounted, list) else []


def _check_mounted(data, brick_dir, base, label, out):
    """Mounted companion material (capture W1, item 4)."""
    params = data.get("parameters") if isinstance(data.get("parameters"), dict) else {}
    seen = set()
    for item in mounted_items(data):
        name = item.get("name")
        p = f"companion.mounted[{name}]"
        if name is not None and not (isinstance(name, str) and NAME_RE.match(name)):
            out.append(f"{label}: {p}.name: {name!r} is not lowercase letters, digits and "
                       "hyphens starting with a letter")
        if name in seen:
            out.append(f"{label}: {p}: duplicate item name")
        seen.add(name)
        pname = item.get("parameter")
        if pname is not None:
            spec = params.get(pname)
            if spec is None:
                out.append(f"{label}: {p}.parameter: {pname} is not a parameter of the brick")
            elif not isinstance(spec, dict) or spec.get("shape") != "node-map":
                out.append(f"{label}: {p}.parameter: {pname} is not a node-map parameter "
                           "(shape: node-map)")
        files = item.get("files")
        for entry in files if isinstance(files, list) else []:
            if not isinstance(entry, dict):
                continue
            source = entry.get("source")
            fp = f"{p}.files[{source}]"
            if source is not None:
                path = _inside(brick_dir, source)
                if not (isinstance(source, str) and source.startswith("companion/")
                        and path is not None):
                    out.append(f"{label}: {fp}.source: {source} is not under companion/")
                elif not path.is_file():
                    out.append(f"{_rel(brick_dir / source, base)}: missing file ({p}.files)")
            _check_target(entry, fp, label, out)
            _check_read_only_mode(entry, fp, label, out)
        node_config = item.get("node_config")
        _check_target(node_config, f"{p}.node_config", label, out)
        _check_read_only_mode(node_config, f"{p}.node_config", label, out)
        _check_resources(item.get("footprint"), f"{p}.footprint", out, label)
        requires = item.get("requires")
        if isinstance(requires, dict):
            if "s6_overlay" in requires:
                problem = _version_prefix_problem(requires["s6_overlay"])
                if problem:
                    out.append(f"{label}: {p}.requires.s6_overlay: {problem}")
            for command in _unknown_commands(requires.get("commands")):
                out.append(f"{label}: {p}.requires.commands: {command} is not in the command "
                           f"vocabulary ({' '.join(COMMAND_VOCABULARY)})")


def _check_receives(receives, label, out):
    """A receiving declaration (capture W1, item 5)."""
    if not isinstance(receives, dict):
        return
    if "s6_overlay" in receives:
        problem = _version_prefix_problem(receives["s6_overlay"])
        if problem:
            out.append(f"{label}: receives.s6_overlay: {problem}")
    for command in _unknown_commands(receives.get("commands")):
        out.append(f"{label}: receives.commands: {command} is not in the command vocabulary "
                   f"({' '.join(COMMAND_VOCABULARY)})")


def check_fault_dir(fault_dir, label_base=None, catalog_root=None):
    """Missing items of a fault folder (format skill, "Fault"). Purposes
    named by applies_to.purposes are looked up under `catalog_root`, by
    default the folder holding faults/."""
    fault_dir = Path(fault_dir)
    base = Path(label_base) if label_base else fault_dir.parent.parent
    catalog_root = Path(catalog_root) if catalog_root else fault_dir.parent.parent
    label = _rel(fault_dir / "fault.yaml", base)
    out = []
    data = _load_yaml(fault_dir / "fault.yaml", label, out)
    if data is None:
        return out
    check_against_schema(data, template_schema("fault.yaml"), label, out=out)
    placeholders(data, label, out=out)
    if not isinstance(data, dict):
        return out
    for rel in ("checks/fixed.sh", "checks/probe.md", "gm.md"):
        if not (fault_dir / rel).is_file():
            out.append(f"{_rel(fault_dir / rel, base)}: missing file")
    if data.get("id") != fault_dir.name:
        out.append(f"{label}: id: {data.get('id')} is not the folder name {fault_dir.name}")
    injection = data.get("injection") or {}
    kind = injection.get("kind")
    if kind == "seed-file" and not injection.get("seed_changes"):
        out.append(f"{label}: injection.seed_changes: missing (kind seed-file)")
    if kind in ("seed-file", "state"):       # a state fault's too (spec D254)
        for change in injection.get("seed_changes") or []:
            material = change.get("material") if isinstance(change, dict) else None
            if material and not (fault_dir / material).is_file():
                out.append(f"{_rel(fault_dir / str(material), base)}: missing file")
    params = data.get("parameters")
    if kind == "state":
        if not injection.get("scripts"):
            out.append(f"{label}: injection.scripts: missing (kind state)")
        for i, item in enumerate(injection.get("scripts") or []):
            script = _script_item(item, i, params, label, out)
            if script is not None and not (fault_dir / script).is_file():
                out.append(f"{_rel(fault_dir / script, base)}: missing file")
    elif kind == TOPOLOGY_KIND:
        _check_topology_injection(data, injection, label, out)
    elif kind == PROVIDER_KIND:
        _check_provider_injection(injection, label, out)
    elif kind not in (None, "seed-file", "parameter"):
        out.append(f"{label}: injection.kind: {kind} is not seed-file, state, parameter, "
                   "topology or provider")
    env_names = {}
    for pname, spec in params.items() if isinstance(params, dict) else ():
        env = fault_env_name(pname)
        if env is None:
            out.append(f"{label}: parameters.{pname}: not a valid environment name once "
                       f"upper-cased with - as _ (FAULT_ then [A-Z][A-Z0-9_]*)")
        elif env in env_names:
            out.append(f"{label}: parameters.{pname}: same environment name {env} as "
                       f"parameter {env_names[env]}")
        else:
            env_names[env] = pname
        if isinstance(spec, dict):
            _check_param_value(spec.get("default"), f"parameters.{pname}.default", label, out)
    if kind == "parameter":
        _check_parameter_changes(injection, env_names, label, out)
    _check_applies_to_versions(data.get("applies_to"), label, out)
    script = (data.get("sealed_check") or {}).get("script")
    if script and not (fault_dir / str(script)).is_file():
        out.append(f"{_rel(fault_dir / str(script), base)}: missing file (sealed_check.script)")
    if "on" in _dict(data.get("sealed_check")):       # capture W3 §10.6 (spec D715)
        _check_on_parameter(data["sealed_check"]["on"], params, f"{label}: sealed_check",
                            "the sealed check", out)
    if True in _dict(data.get("sealed_check")):
        out.append(f"{label}: sealed_check: a key YAML read as true: a bare on: is a boolean; "
                   'write "on": <parameter>')
    kinds = _resolution_kinds(data)
    acceptance = data.get("acceptance") or {}
    for kind_name, key in (("propose", "proposal"), ("fix", "fix"), ("improve", "improvement")):
        if kind_name in kinds and not acceptance.get(key):
            out.append(f"{label}: acceptance.{key}: missing (resolutions lists {kind_name})")
    for i, res in enumerate(data.get("resolutions") or []):
        if isinstance(res, dict) and res.get("kind") not in FAULT_RESOLUTION_KINDS:
            out.append(f"{label}: resolutions[{i}].kind: {res.get('kind')} is not one of "
                       f"{', '.join(FAULT_RESOLUTION_KINDS)}")
    _check_fault_v03(data, label, out)
    _check_fault_v04(data, label, catalog_root, out)
    _check_fault_options(data, label, out)
    _check_fault_v06(data, label, out)
    return out


def script_on(item):
    """The parameter naming the node an `injection.scripts` item runs on
    (`{script: <path>, on: <parameter>}`, v0.5 capture W5, Preflight
    corrections item 1 (a)), or None for a bare path, run on the instance's
    node."""
    return item.get("on") if isinstance(item, dict) else None


def script_path(item):
    """The path of an `injection.scripts` item, bare or `{script, on}`."""
    return str(item.get("script")) if isinstance(item, dict) else str(item)


def _script_item(item, i, params, label, out):
    """A state fault's script: a bare path, or `{script: <path>, on:
    <parameter>}`, the parameter a required one of the fault, whose value
    in the instance names the node the script runs on (W5 Preflight
    corrections item 1 (a), spec D459). The path, or None when malformed."""
    if not isinstance(item, dict):
        return str(item)
    p = f"{label}: injection.scripts[{i}]"
    unknown = sorted(str(k) for k in item if k not in SCRIPT_ITEM_KEYS)
    if unknown:
        out.append(f"{p}: {', '.join(unknown)}: not a key of a script item (a path, or "
                   "{script: <path>, on: <parameter>})")
    script, on = item.get("script"), item.get("on")
    if not (isinstance(script, str) and script):
        out.append(f"{p}.script: missing (a script item with on: names its script)")
        script = None
    _check_on_parameter(on, params, p, "the script", out)
    return script


def _check_on_parameter(on, params, p, what, out):
    """`<p>.on`: a required parameter of the fault, whose value in the
    instance names the node `what` runs on (spec D459; a sealed check's,
    capture W3 §10.6, spec D715)."""
    spec = _dict(params).get(on) if isinstance(on, str) else None
    if not (isinstance(on, str) and on):
        out.append(f"{p}.on: missing (the fault parameter naming the node {what} runs on)")
    elif not isinstance(params, dict) or on not in params:
        out.append(f"{p}.on: {on} is not a parameter of the fault (the parameter whose value "
                   f"names the node {what} runs on)")
    elif not _dict(spec).get("required"):
        out.append(f"{p}.on: parameter {on} is not required (required: true): the node {what} "
                   "runs on is the instance's choice")


def _check_topology_injection(data, injection, label, out):
    """`injection.kind: topology` (W5 Preflight corrections item 1 (b),
    spec D459): planted at render by the scenario's topology itself, with
    no seed change, script or parameter change; only with option_absent."""
    if "option_absent" not in data:
        out.append(f"{label}: injection.kind: topology, but the fault has no option_absent (a "
                   "topology fault plants an option's absence, the scenario's node not "
                   "choosing it)")
    if injection.get("stage") not in (None, "seed"):
        out.append(f"{label}: injection.stage: {injection['stage']}, but a topology fault is "
                   "planted at render (seed)")
    for key in ("seed_changes", "scripts", "parameter_changes"):
        if key in injection:
            out.append(f"{label}: injection.{key}: a topology fault has none (the scenario's "
                       "topology plants it)")


def _check_fault_v03(data, label, out):
    """v0.3's fault keys (master spec 6.3, 6.7; capture W1 of v0.3, item 2):
    aging, evidence locations, the behavioural flag."""
    aging = data.get("aging")
    if isinstance(aging, dict):
        if "technique" in aging and aging["technique"] not in AGING_TECHNIQUES:
            out.append(f"{label}: aging.technique: {aging['technique']} is not "
                       f"{' or '.join(AGING_TECHNIQUES)} (the only technique in v0.3)")
        if "minimum" in aging:
            try:
                parse_duration(aging["minimum"])
            except ValueError as exc:
                out.append(f"{label}: aging.minimum: {exc}")
    evidence = data.get("evidence")
    for i, item in enumerate(evidence if isinstance(evidence, list) else []):
        where = _dict(item).get("where")
        if where is None:
            continue                     # reported as missing
        p = f"{label}: evidence[{i}].where"
        kind, _, name = where.partition(":") if isinstance(where, str) else ("", "", "")
        if where in ("node", "bastion"):
            continue
        if kind == "report" and REPORT_TOOL_RE.match(name):
            continue
        if kind == "ui":
            out.append(f"{p}: {where}: a fault never reads through a web interface, whose routes "
                       "only the scenario knows; the answer key carries that reading (D145)")
        elif kind == "node" and name:
            out.append(f"{p}: {where}: a fault reads at node (its target node); a reading on "
                       "another node is the scenario's, in its answer key (D167)")
        else:
            out.append(f"{p}: {where!r} is not node, bastion or report:<tool> (the tool in "
                       "lowercase)")
    sealed = _dict(data.get("sealed_check"))
    if "behavioural" in sealed and not isinstance(sealed["behavioural"], bool):
        out.append(f"{label}: sealed_check.behavioural: {sealed['behavioural']!r} is not a "
                   "boolean")


def _check_fault_v04(data, label, catalog_root, out):
    """v0.4's fault keys (master spec 6.3, 6.9; capture W1 item 3):
    applies_to.purposes, sealed_check.judges, needs_unshared_host."""
    applies = _dict(data.get("applies_to"))
    purposes = applies.get("purposes")
    if "purposes" in applies and not isinstance(purposes, list):
        out.append(f"{label}: applies_to.purposes: not a list of purpose ids")
    for pid in purposes if isinstance(purposes, list) else []:
        if not (isinstance(pid, str) and PURPOSE_ID_RE.match(pid)):
            out.append(f"{label}: applies_to.purposes: {pid!r} is not a purpose id "
                       "([a-z][a-z0-9-]*)")
        elif not (Path(catalog_root) / "purposes" / pid / "purpose.yaml").is_file():
            out.append(f"{label}: applies_to.purposes: {pid} is not a purpose (no "
                       f"purposes/{pid}/purpose.yaml in the catalog)")
    sealed = _dict(data.get("sealed_check"))
    if "judges" in sealed:
        if sealed["judges"] not in JUDGES:
            out.append(f"{label}: sealed_check.judges: {sealed['judges']!r} is not "
                       f"{' or '.join(JUDGES)} (absent: the check judges the live state)")
        if sealed.get("behavioural") is True:
            out.append(f"{label}: sealed_check.judges: never with behavioural: true (a check "
                       "judging runs or triggers takes no window; master spec 6.2)")
    if "needs_unshared_host" in data and not isinstance(data["needs_unshared_host"], bool):
        out.append(f"{label}: needs_unshared_host: {data['needs_unshared_host']!r} is not a "
                   "boolean")


def fault_judges(fault_data):
    """runs or triggers when the fault's sealed check judges a purpose's
    runs or triggers, else None (master spec 6.3)."""
    judges = _dict(fault_data.get("sealed_check")).get("judges")
    return judges if judges in JUDGES else None


def fault_aging_minimum(fault_data):
    """Seconds of a fault definition's aging.minimum, or None when it is not
    a duration (reported with the fault)."""
    try:
        return parse_duration(_dict(fault_data.get("aging")).get("minimum"))
    except ValueError:
        return None


def is_behavioural(fault_data):
    return _dict(fault_data.get("sealed_check")).get("behavioural") is True


def _check_parameter_changes(injection, env_names, label, out):
    """A `parameter` injection (capture W1, item 8): well-formed changes,
    planted at render, `{NAME}` naming a parameter of the fault."""
    if injection.get("stage") not in (None, "seed"):
        out.append(f"{label}: injection.stage: {injection['stage']}, but a parameter fault is "
                   "planted at render (seed)")
    changes = injection.get("parameter_changes")
    if not changes:
        out.append(f"{label}: injection.parameter_changes: missing (kind parameter)")
        return
    for i, change in enumerate(changes if isinstance(changes, list) else []):
        if not isinstance(change, dict):
            continue
        p = f"injection.parameter_changes[{i}]"
        op = change.get("op")
        if op not in PARAMETER_OPS:
            if op is not None:
                out.append(f"{label}: {p}.op: {op} is not one of {', '.join(PARAMETER_OPS)}")
        else:
            for key in ("entry", "item", "value"):
                if key in PARAMETER_OPS.get(op, ()) and key not in change:
                    out.append(f"{label}: {p}.{key}: missing (op {op})")
                elif key in change and key not in PARAMETER_OPS.get(op, ()):
                    out.append(f"{label}: {p}.{key}: not used by op {op}")
        for key in ("entry", "item", "value"):
            value = change.get(key)
            if isinstance(value, (list, dict)):
                out.append(f"{label}: {p}.{key}: a list or map; use a scalar")
            for name in SUBSTITUTION_RE.findall(value) if isinstance(value, str) else ():
                if FAULT_ENV_PREFIX + name not in env_names:
                    out.append(f"{label}: {p}.{key}: {{{name}}} names no parameter of the "
                               "fault")


def _check_applies_to_versions(applies_to, label, out):
    """Brick versions one by one, exact strings, never ranges (capture W1,
    item 8; master spec 6.4)."""
    bricks = _dict(applies_to).get("bricks")
    for i, entry in enumerate(bricks if isinstance(bricks, list) else []):
        versions = _dict(entry).get("versions")
        for version in versions if isinstance(versions, list) else []:
            if not (isinstance(version, str) and EXACT_VERSION_RE.match(version)):
                out.append(f"{label}: applies_to.bricks[{_item_label(entry, i)}].versions: "
                           f"{version!r} is not an exact version string (one by one, never "
                           "a range)")
        if isinstance(entry, dict) and "engines" in entry:
            problem = engine_range_problem(entry["engines"])
            if problem:
                out.append(f"{label}: applies_to.bricks[{_item_label(entry, i)}].engines: "
                           f"{problem}")


def _resolution_kinds(fault_data):
    return {r.get("kind") for r in fault_data.get("resolutions") or [] if isinstance(r, dict)}


def find_definition(kind, ref_id, ref_version, scenario_dir, catalog_root):
    """(Definition or None, problem or None, missing items of the definition)."""
    folder = "bricks" if kind == "brick" else "faults"
    if not isinstance(ref_id, str) or not NAME_RE.match(ref_id):
        return None, f"{kind} id {ref_id!r} is not a valid id", []
    candidates = [(Path(scenario_dir) / folder / ref_id, "scenario", Path(scenario_dir)),
                  (Path(catalog_root) / folder / ref_id, "catalog", Path(catalog_root))]
    for directory, source, base in candidates:
        if not (directory / f"{kind}.yaml").is_file():
            continue
        if kind == "brick":
            missing = check_brick_dir(directory, label_base=base)
        else:
            missing = check_fault_dir(directory, label_base=base, catalog_root=catalog_root)
        data = yaml.safe_load((directory / f"{kind}.yaml").read_text(encoding="utf-8")) \
            if not any("cannot be read" in m for m in missing) else None
        if not isinstance(data, dict):
            return None, None, missing
        found = str(data.get("version"))
        if found != str(ref_version):
            return None, (f"pins {ref_id} {ref_version}, but "
                          f"{_rel(directory / f'{kind}.yaml', base)} has version {found}"), []
        engine = default_engine(data) if kind == "brick" else None
        return Definition(kind, ref_id, found, directory, data, source, engine), None, missing
    return None, (f"{kind} {ref_id} not found (looked in {folder}/{ref_id}/ of the "
                  f"scenario, then of the catalog)"), []


def check_scenario(scenario_dir, catalog_root=REPO_ROOT,
                   reservation_ratio=DEFAULT_RESERVATION_RATIO):
    """(Scenario or None, missing items). The Scenario is returned only when
    nothing is missing. A server's resources are derived from its type, its
    reservations from `reservation_ratio` (v1.1 master spec 6.5)."""
    sdir = Path(scenario_dir).resolve()
    out = []
    if not sdir.is_dir():
        return None, [f"{scenario_dir}: not a folder"]
    label = "scenario.yaml"
    data = _load_yaml(sdir / label, label, out)
    if data is None:
        return None, out
    check_against_schema(data, template_schema("scenario.yaml"), label, out=out)
    placeholders(data, label, out=out)
    if not isinstance(data, dict):
        return None, out
    _check_information(data, sdir, out)

    nodes = [n for n in data.get("nodes") or [] if isinstance(n, dict)]
    node_names = [n.get("name") for n in nodes]
    network_names = {n.get("name") for n in data.get("networks") or [] if isinstance(n, dict)}
    for name in sorted({n for n in node_names if node_names.count(n) > 1}, key=str):
        out.append(f"{label}: nodes[{name}]: duplicate node name")

    bricks = {}
    for node in nodes:
        brick = _check_node(node, sdir, catalog_root, network_names, out)
        if brick is not None:
            bricks[node.get("name")] = brick

    third = _check_third_parties(data, nodes, bricks, out, sdir, catalog_root)
    apis = _api_files(nodes, bricks, sdir, out)
    http = _http_context(nodes, bricks, third, apis)
    _check_node_maps(nodes, bricks, out)
    routes = _check_web_routes(nodes, bricks, out, http)

    for i, flow in enumerate(data.get("flows") or []):
        if isinstance(flow, dict):
            for end in ("from", "to"):
                if end in flow and flow[end] not in node_names:
                    out.append(f"{label}: flows[{i}].{end}: {flow[end]} is not a node")

    scheduled = has_scheduler_nodes(data)
    minimum = _check_aging(data, nodes, out)
    faults = _check_faults(data, nodes, bricks, sdir, catalog_root, out)
    _check_servers(data, nodes, bricks, faults, sdir, catalog_root, reservation_ratio, out)
    _check_provider_faults(data, nodes, faults, out)
    _check_planting(data, faults, scheduled, minimum, out)
    answer_key = _check_answer_key(data, nodes, bricks, faults, routes, sdir, out)
    _check_difficulty(data, out, len(_list(_dict(answer_key).get("changes"))))
    _check_issues(data, nodes, bricks, faults, expectation_ids(answer_key), out,
                  false_alarm_ids(answer_key), change_issue_ids(answer_key))
    _check_v12(data, nodes, bricks, answer_key, sdir, out)
    _check_panel_page(data, faults, sdir, out)
    _check_designed_for(data, nodes, out)
    _check_customer_timezone(nodes, scheduled, sdir, out)
    _check_retention(data, nodes, bricks, faults, scheduled, minimum, sdir, out)
    _check_postgres_seeds(nodes, bricks, sdir, out)
    _check_scheduler_files(data, nodes, faults, minimum, sdir, out, http)
    creates = {}
    for node in nodes:
        created = node_creates(sdir, data, node, catalog_root)
        if created is not None:
            creates[node.get("name")] = created
    _check_v04(data, nodes, creates, sdir, catalog_root, out)
    _check_composition(data, sdir, catalog_root, out)
    _check_v05(data, nodes, bricks, faults, answer_key, third, apis, http, sdir, catalog_root,
               out)
    _check_v06(data, nodes, faults, scheduled, minimum, sdir, out)
    _check_domain_engines(data, bricks, catalog_root, out)
    _check_network_overview(data, nodes, faults, sdir, catalog_root, out)

    if out:
        return None, out
    return Scenario(sdir, data, answer_key, bricks, faults), []


def load_scenario(scenario_dir, catalog_root=REPO_ROOT,
                  reservation_ratio=DEFAULT_RESERVATION_RATIO):
    """The checked Scenario; raises IncompleteScenario listing every missing item."""
    scenario, missing = check_scenario(scenario_dir, catalog_root, reservation_ratio)
    if missing:
        raise IncompleteScenario(scenario_dir, missing)
    return scenario


def _check_information(data, sdir, out):
    label = "scenario.yaml"
    sid = data.get("id")
    if sid is not None and not (isinstance(sid, str) and NAME_RE.match(sid)):
        out.append(f"{label}: id: {sid!r} is not lowercase letters, digits and hyphens "
                   "starting with a letter")
    minutes = data.get("session_length_minutes")
    if minutes is not None:
        if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes <= 0:
            out.append(f"{label}: session_length_minutes: {minutes!r} is not a number of minutes")
        elif minutes > MAX_SESSION_MINUTES:
            out.append(f"{label}: session_length_minutes: {minutes} is more than "
                       f"{MAX_SESSION_MINUTES}")
    origin = data.get("origin")
    if origin is not None and origin not in ORIGINS:
        out.append(f"{label}: origin: {origin} is not one of {', '.join(ORIGINS)}")
    date = data.get("date")
    if date is not None and not isinstance(date, datetime.date):
        out.append(f"{label}: date: {date!r} is not YYYY-MM-DD")
    files = ["README.md", "player/README.md", "player/story.md", "player/issues.md",
             "gm/answer-key.yaml"]
    if isinstance(data.get("brief"), str):
        files.insert(1, data["brief"])
    for rel in files:
        path = _inside(sdir, rel)
        if path is None or not path.is_file():
            out.append(f"{rel}: missing file")


def _check_node(node, sdir, catalog_root, network_names, out):
    label = "scenario.yaml"
    name = node.get("name")
    p = f"nodes[{name}]"
    if name is not None and not (isinstance(name, str) and NAME_RE.match(name)):
        out.append(f"{label}: {p}.name: {name!r} is not a valid node name")
    ref = node.get("brick")
    if not isinstance(ref, dict) or "id" not in ref or "version" not in ref:
        return None
    brick, problem, missing = find_definition("brick", ref["id"], ref["version"],
                                              sdir, catalog_root)
    out.extend(missing)
    if problem:
        out.append(f"{label}: {p}.brick: {problem}")
    if brick is None:
        return None
    b = brick.data
    _check_engine_pin(ref, brick, p, out)

    role = node.get("role")
    if role is not None and role not in (b.get("roles") or []):
        out.append(f"{label}: {p}.role: {role} is not one of the brick's roles "
                   f"({', '.join(map(str, b.get('roles') or []))})")
    policy = node.get("write_policy")
    if policy is not None:
        if policy not in WRITE_POLICIES:
            out.append(f"{label}: {p}.write_policy: {policy} is not one of "
                       f"{', '.join(WRITE_POLICIES)}")
        elif policy not in (b.get("write_policies") or []):
            out.append(f"{label}: {p}.write_policy: {policy} is not supported by brick "
                       f"{brick.id} ({', '.join(b.get('write_policies') or [])})")
    if "write_overrides" in node:
        _check_write_overrides(node, brick, p, out)
    if "options" in node:
        _check_node_options(node, brick, p, out)
    if "stateful" in node and node["stateful"] != b.get("stateful"):
        out.append(f"{label}: {p}.stateful: {node['stateful']} differs from the brick's "
                   f"{b.get('stateful')}")
    for net in node.get("networks") or []:
        if net not in network_names:
            out.append(f"{label}: {p}.networks: {net} is not a declared network")

    params = node.get("parameters") or {}
    brick_params = b.get("parameters") or {}
    if isinstance(params, dict):
        for pname, spec in brick_params.items():
            if isinstance(spec, dict) and spec.get("required") and pname not in params:
                out.append(f"{label}: {p}.parameters.{pname}: missing (required by brick "
                           f"{brick.id})")
        for pname, value in params.items():
            if pname not in brick_params:
                out.append(f"{label}: {p}.parameters.{pname}: not a parameter of brick "
                           f"{brick.id}")
                continue
            spec = brick_params[pname] if isinstance(brick_params[pname], dict) else {}
            shape = spec.get("shape")
            if shape is None and isinstance(value, (list, dict)):
                out.append(f"{label}: {p}.parameters.{pname}: a list or map, but brick "
                           f"{brick.id} declares it a scalar (no shape)")
            elif shape is not None and not isinstance(value, dict):
                out.append(f"{label}: {p}.parameters.{pname}: not a map (shape {shape} of "
                           f"brick {brick.id})")

    _check_resources(node.get("resources"), f"{p}.resources", out)

    ports = node.get("published_ports") or []
    if ports and "bastion" not in (b.get("roles") or []):
        out.append(f"{label}: {p}.published_ports: only the bastion publishes a port in v0.1")
    for i, port in enumerate(ports if isinstance(ports, list) else []):
        if not (isinstance(port, dict) and _is_port(port.get("port"))
                and _is_port(port.get("default"))):
            out.append(f"{label}: {p}.published_ports[{i}]: needs port and default, "
                       "both port numbers")

    seed_files = node.get("seed_files") or {}
    declared = list((b.get("seed") or {}).get("files") or [])
    optional = seed_optional(b)
    if isinstance(seed_files, dict):
        for fname in declared:
            if fname not in seed_files and not is_seed_folder_entry(fname) \
                    and fname not in optional:
                out.append(f"{label}: {p}.seed_files: no entry for the brick's seed file "
                           f"{fname}")
        for fname, rel in seed_files.items():
            if fname not in declared:
                out.append(f"{label}: {p}.seed_files.{fname}: not a seed file of brick "
                           f"{brick.id}")
            if is_seed_folder_entry(fname):
                _check_seed_folder(sdir, rel, f"{p}.seed_files.{fname}", out)
                continue
            path = _inside(sdir, rel)
            if path is None or not path.is_file():
                out.append(f"{rel}: missing file ({p}.seed_files.{fname})")

    _check_knobs(node, brick, sdir, out)

    data_spec = node.get("data")
    if isinstance(data_spec, dict) and data_spec.get("file"):
        path = _inside(sdir, data_spec["file"])
        if path is None or not path.is_file():
            out.append(f"{data_spec['file']}: missing file ({p}.data.file)")
    return brick


def _check_engine_pin(ref, brick, p, out):
    """A node's `engine` and `pair` (master spec 5.3; capture W1 §1.2): the
    engine one of the brick's, never retired, the default filled in; the pair
    engine in the engine's pair_with. Sets the Definition's engine and pair
    and resolves the volumes' {engine} token (capture W1 §2.3)."""
    label = "scenario.yaml"
    engines = brick_engines(brick.data)
    shown = f"brick {brick.id} {brick.version}"
    if "engine" in ref:
        eid = engine_id(ref["engine"])
        if eid is None:
            out.append(f"{label}: {p}.brick.engine: {ref['engine']!r} is not an engine id (a "
                       "dotted number, \"13\")")
        elif not engines and eid != brick.engine:
            out.append(f"{label}: {p}.brick.engine: {eid}, but {shown} declares no engines: "
                       f"its one engine is {brick.engine}")
        elif engines and eid not in engines:
            out.append(f"{label}: {p}.brick.engine: {eid} is not an engine of {shown} "
                       f"({', '.join(engines)})")
        elif engines and _dict(engines[eid]).get("status") == "retired":
            out.append(f"{label}: {p}.brick.engine: {eid} is retired in {shown}: refused in a "
                       "new scenario (master spec 5.2)")
        else:
            brick.engine = eid
    if "pair" in ref:
        pid = engine_id(ref["pair"])
        pair_with = [engine_id(e) for e in _dict(brick.engine_entry).get("pair_with") or []] \
            if isinstance(_dict(brick.engine_entry).get("pair_with"), list) else []
        if pid is None:
            out.append(f"{label}: {p}.brick.pair: {ref['pair']!r} is not an engine id (a dotted "
                       "number, \"13\")")
        elif not engines:
            out.append(f"{label}: {p}.brick.pair: {shown} declares no engines: no pair image")
        elif pid not in engines:
            out.append(f"{label}: {p}.brick.pair: {pid} is not an engine of {shown} "
                       f"({', '.join(engines)})")
        elif _dict(engines[pid]).get("status") == "retired":
            out.append(f"{label}: {p}.brick.pair: {pid} is retired in {shown}")
        elif pid not in pair_with:
            out.append(f"{label}: {p}.brick.pair: {pid} is not in engine {brick.engine}'s "
                       f"pair_with ({', '.join(e for e in pair_with if e) or 'none'})")
        else:
            brick.pair = pid
    # On a pair node, a volume's pair_path replaces its path (capture W3 §14.2).
    for volume in brick.data.get("volumes") or [] \
            if isinstance(brick.data.get("volumes"), list) else []:
        if not isinstance(volume, dict):
            continue
        if brick.pair is not None and isinstance(volume.get("pair_path"), str):
            volume["path"] = volume["pair_path"]
        if isinstance(volume.get("path"), str) and brick.engine is not None:
            volume["path"] = volume["path"].replace(ENGINE_TOKEN, brick.engine)


def _check_brick_engines(data, brick_dir, base, label, out):
    """`technology.default_engine` and `engines:` (master spec 5.2; capture
    W1 §1.1): a brick with engines: has a default engine and no
    technology.version, one current entry, which is the default; each
    entry's fields. A brick without engines: keeps technology.version, its
    one implicit engine."""
    technology = _dict(data.get("technology"))
    if not has_engines(data):
        if "engines" in data:
            out.append(f"{label}: engines: not a list of engine entries")
        if "default_engine" in technology:
            out.append(f"{label}: technology.default_engine: only with engines: (a brick without "
                       "them keeps technology.version)")
        if "version" not in technology:
            out.append(f"{label}: technology.version: missing (a brick without engines:)")
        return
    if "version" in technology:
        out.append(f"{label}: technology.version: replaced by technology.default_engine on a "
                   "brick with engines: (master spec 5.2)")
    default = engine_id(technology.get("default_engine"))
    if "default_engine" not in technology:
        out.append(f"{label}: technology.default_engine: missing (a brick with engines:)")
    elif default is None:
        out.append(f"{label}: technology.default_engine: {technology['default_engine']!r} is not "
                   "an engine id (a dotted number, \"13\")")
    entries = data["engines"]
    seen, suffixes, current = [], set(), []
    engines = brick_engines(data)
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            out.append(f"{label}: engines[{i}]: not a mapping")
            continue
        eid = engine_id(entry.get("engine"))
        p = f"engines[{eid or i}]"
        if "engine" in entry and eid is None:
            out.append(f"{label}: {p}.engine: {entry['engine']!r} is not an engine id (a dotted "
                       "number, \"13\")")
        elif eid in seen:
            out.append(f"{label}: {p}: duplicate engine")
        seen.append(eid)
        status = entry.get("status")
        if "status" in entry and status not in ENGINE_STATUSES:
            out.append(f"{label}: {p}.status: {status} is not one of {', '.join(ENGINE_STATUSES)}")
        if status == "current":
            current.append(eid)
            if entry.get("built") is not True:
                out.append(f"{label}: {p}.built: the current engine is built at every release "
                           "(built: true)")
        minor = entry.get("minor")
        if "minor" in entry and eid is not None and not (
                isinstance(minor, str) and ENGINE_ID_RE.match(minor)
                and minor.startswith(f"{eid}.")):
            out.append(f"{label}: {p}.minor: {minor!r} is not a quoted release of engine {eid} "
                       f"(\"{eid}.<n>\")")
        if "upstream_eol" in entry and not isinstance(entry["upstream_eol"], datetime.date):
            out.append(f"{label}: {p}.upstream_eol: {entry['upstream_eol']!r} is not YYYY-MM-DD")
        _check_engine_source(entry.get("source"), p, label, out)
        suffix = entry.get("image_suffix")
        if "image_suffix" in entry:
            if not (isinstance(suffix, str) and IMAGE_SUFFIX_RE.match(suffix)):
                out.append(f"{label}: {p}.image_suffix: {suffix!r} is not lowercase letters, "
                           "digits, dots and hyphens (pg13)")
            elif suffix in suffixes:
                out.append(f"{label}: {p}.image_suffix: {suffix} is another engine's")
            suffixes.add(suffix)
        for key in ("built", "managed"):
            if key in entry and not isinstance(entry[key], bool):
                out.append(f"{label}: {p}.{key}: not a boolean")
        knobs = entry.get("knobs")
        if "knobs" in entry and not (isinstance(knobs, dict)
                                     and all(isinstance(v, dict) for v in knobs.values())):
            out.append(f"{label}: {p}.knobs: not a map of setting -> the fields that differ "
                       "({password_encryption: {default: md5}})")
        removed = entry.get("settings_removed_after")
        if "settings_removed_after" in entry and not (
                isinstance(removed, list) and all(isinstance(s, str) for s in removed)):
            out.append(f"{label}: {p}.settings_removed_after: not a list of setting names")
        pair_with = entry.get("pair_with")
        if "pair_with" in entry and not isinstance(pair_with, list):
            out.append(f"{label}: {p}.pair_with: not a list of engines")
        for other in pair_with if isinstance(pair_with, list) else []:
            oid = engine_id(other)
            if oid is None or oid not in engines:
                out.append(f"{label}: {p}.pair_with: {other!r} is not an engine of the brick")
            elif oid == eid:
                out.append(f"{label}: {p}.pair_with: {oid} is the engine itself")
        build = entry.get("build")
        if "build" in entry:
            dockerfile = _dict(build).get("dockerfile")
            path = _inside(brick_dir, dockerfile) if isinstance(dockerfile, str) else None
            if not isinstance(build, dict) or set(build) != {"dockerfile"}:
                out.append(f"{label}: {p}.build: not {{dockerfile: <path in the brick folder>}}")
            elif path is None:
                out.append(f"{label}: {p}.build.dockerfile: {dockerfile!r} is not a path in the "
                           "brick folder")
            elif not path.is_file():
                out.append(f"{_rel(brick_dir / dockerfile, base)}: missing file "
                           f"({p}.build.dockerfile)")
    _check_pair_paths(data, entries, label, out)
    if len(current) != 1:
        out.append(f"{label}: engines: {len(current)} entries of status current; exactly one, "
                   "the default engine (master spec 5.2)")
    elif default is not None and current[0] != default:
        out.append(f"{label}: technology.default_engine: {default}, but the current engine is "
                   f"{current[0]}")
    if default is not None and default not in engines:
        out.append(f"{label}: technology.default_engine: {default} is not an engine of the "
                   "brick (engines:)")


def _check_pair_paths(data, entries, label, out):
    """`pair_path` (capture W3 §14.2): where a pair node mounts the volume, an
    absolute path without the {engine} token; required on every {engine}
    volume of a brick one of whose engines pairs (a non-empty pair_with)."""
    pairs = any(isinstance(e, dict) and isinstance(e.get("pair_with"), list) and e["pair_with"]
                for e in entries)
    for i, volume in enumerate(data.get("volumes") or []
                               if isinstance(data.get("volumes"), list) else []):
        if not isinstance(volume, dict):
            continue
        p = f"volumes[{_item_label(volume, i)}].pair_path"
        pair_path = volume.get("pair_path")
        if "pair_path" in volume:
            problem = _path_problem(pair_path)
            if problem:
                out.append(f"{label}: {p}: {problem}")
            elif ENGINE_TOKEN in pair_path:
                out.append(f"{label}: {p}: {pair_path} holds {ENGINE_TOKEN}: both engines' "
                           "clusters live under it (capture W3 §14.2)")
        elif pairs and ENGINE_TOKEN in str(volume.get("path", "")):
            out.append(f"{label}: {p}: missing (the path holds {ENGINE_TOKEN} and an engine has "
                       "a pair_with: where a pair node mounts the volume; capture W3 §14.2)")


def _check_engine_source(source, p, label, out):
    """An engine entry's `source` (capture W1 §1.1): {kind, packages}, each
    package keyed by a Dockerfile build argument."""
    if source is None:
        return
    if not isinstance(source, dict):
        out.append(f"{label}: {p}.source: not {{kind, packages}}")
        return
    if "kind" in source and source["kind"] not in ENGINE_SOURCE_KINDS:
        out.append(f"{label}: {p}.source.kind: {source['kind']} is not one of "
                   f"{', '.join(ENGINE_SOURCE_KINDS)}")
    packages = source.get("packages")
    if "packages" in source and not isinstance(packages, dict):
        out.append(f"{label}: {p}.source.packages: not a map of build argument -> package "
                   "version")
    for arg, version in packages.items() if isinstance(packages, dict) else ():
        if not (isinstance(arg, str) and ENGINE_BUILD_ARG_RE.match(arg)):
            out.append(f"{label}: {p}.source.packages.{arg}: not a build argument's name "
                       "([A-Z][A-Z0-9_]*)")
        elif arg in ENGINE_RESERVED_BUILD_ARGS:
            out.append(f"{label}: {p}.source.packages.{arg}: reserved for the build itself "
                       f"({', '.join(ENGINE_RESERVED_BUILD_ARGS)})")
        elif arg == PAIR_BUILD_ARG or arg.startswith(f"{PAIR_BUILD_ARG}_"):
            out.append(f"{label}: {p}.source.packages.{arg}: PAIR, PAIR_SOURCE and PAIR_* are "
                       "the pair build's own (capture W3 §14.1)")
        if not isinstance(version, str):
            out.append(f"{label}: {p}.source.packages.{arg}: {version!r} is not a quoted package "
                       "version")


def _is_port(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 < value < 65536


def is_seed_folder_entry(fname):
    """A brick's seed entry ending in / (builders/): a folder of files the
    scenario names, optional in its seed_files (capture W1 of v0.3, item 3)."""
    return isinstance(fname, str) and fname.endswith("/")


def seed_optional(brick_data):
    """The plain seed files a node of the brick may leave out of its
    seed_files (brick.yaml seed.optional; v0.4 master spec 6.4)."""
    optional = _dict(brick_data.get("seed")).get("optional")
    return [f for f in optional if isinstance(f, str)] if isinstance(optional, list) else []


def _check_seed_folder(sdir, rel, p, out):
    path = _inside(sdir, rel)
    if path is None or not path.is_dir():
        out.append(f"{rel}: missing folder ({p})")
        return
    files = 0
    for entry in sorted(path.iterdir()):
        shown = f"{str(rel).rstrip('/')}/{entry.name}"
        if entry.is_dir():
            out.append(f"{shown}: a subfolder; a folder seed entry holds files only ({p})")
        elif not SEED_ENTRY_FILE_RE.match(entry.name):
            out.append(f"{shown}: not a seed file name ([A-Za-z0-9_][A-Za-z0-9_.-]*) ({p})")
        elif entry.is_file():
            files += 1
    if not files:
        out.append(f"{rel}: holds no file ({p})")


def _check_write_overrides(node, brick, p, out):
    """write_overrides (master spec 6.1; W1 items 1 and 3, D170): on a
    report-only node only, each entry one of the brick's writable_paths."""
    label = "scenario.yaml"
    overrides = node.get("write_overrides")
    policy = node.get("write_policy")
    if policy != "report-only":
        out.append(f"{label}: {p}.write_overrides: only a report-only node has overrides (its "
                   f"write_policy is {policy})")
    writable = [str(w) for w in brick.data.get("writable_paths") or []] \
        if isinstance(brick.data.get("writable_paths"), list) else []
    for path in overrides if isinstance(overrides, list) else []:
        if isinstance(path, str) and re.search(r"\s", path):
            out.append(f"{label}: {p}.write_overrides: {path!r} contains whitespace")
        elif path not in writable:
            out.append(f"{label}: {p}.write_overrides: {path} is not one of brick {brick.id}'s "
                       f"writable_paths ({', '.join(writable) or 'none'})")


def is_scheduler_node(node):
    return isinstance(node, dict) and _dict(node.get("brick")).get("id") == SCHEDULER_BRICK


def has_scheduler_nodes(data):
    """Whether the scenario has a scheduler node, and so ages (D157, D158)."""
    nodes = data.get("nodes")
    return any(is_scheduler_node(n) for n in nodes) if isinstance(nodes, list) else False


def _under(path, base):
    return path == base or path.startswith(base.rstrip("/") + "/")


def fixable_path(node, path):
    """Whether players may change `path` on the node: its policy is fixable,
    or the path is an override or lies under one (W1 item 3)."""
    if node.get("write_policy") == "fixable":
        return True
    overrides = node.get("write_overrides")
    return isinstance(path, str) and any(
        isinstance(o, str) and _under(path, o)
        for o in (overrides if isinstance(overrides, list) else []))


def fix_policy(node, brick_data, fault_data):
    """The write policy a fix of the fault meets on the node (master spec 6.1,
    D143): fixable when every file a seed-file fault changes lands, by the
    brick's seed.paths, on a fixable path; the node's own policy otherwise
    (a state or parameter fault keeps the node's)."""
    policy = node.get("write_policy")
    injection = _dict(fault_data.get("injection"))
    if policy == "fixable" or injection.get("kind") != "seed-file":
        return policy
    paths = _dict(_dict(brick_data.get("seed")).get("paths"))
    changes = injection.get("seed_changes")
    files = [c.get("file") for c in changes if isinstance(c, dict)] \
        if isinstance(changes, list) else []
    if files and all(fixable_path(node, paths.get(f)) for f in files):
        return "fixable"
    return policy


def _check_resources(resources, p, out, label="scenario.yaml"):
    if not isinstance(resources, dict):
        return
    for section, keys in (("limits", ("cpu", "memory")),
                          ("reservations", ("cpu", "memory", "disk"))):
        values = resources.get(section)
        if not isinstance(values, dict):
            continue
        for key in keys:
            if values.get(key) is None:
                continue
            try:
                (parse_cpu if key == "cpu" else parse_size)(values[key])
            except ValueError as exc:
                out.append(f"{label}: {p}.{section}.{key}: {exc}")


def _dict(value):
    return value if isinstance(value, dict) else {}


def _node_parameter(node, brick_data, pname):
    """A node's value for a brick parameter: as scenario.yaml states it, else
    the brick's default."""
    params = _dict(node.get("parameters"))
    if pname in params:
        return params[pname]
    return _dict(_dict(brick_data.get("parameters")).get(pname)).get("default")


def _shaped(brick_data, shape):
    return [name for name, spec in _dict(brick_data.get("parameters")).items()
            if _dict(spec).get("shape") == shape]


def _check_node_maps(nodes, bricks, out):
    """node-map parameters as scenario.yaml states them, before any parameter
    fault applies, and what each receiving node provides to the material
    mounted into it (capture W1, items 4 to 6; master spec 6.1, 7.1)."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    for node in nodes:
        name = node.get("name")
        brick = bricks.get(name)
        if brick is None:
            continue
        mounted = {item.get("parameter"): item for item in mounted_items(brick.data)}
        params = _dict(node.get("parameters"))
        for pname in _shaped(brick.data, "node-map"):
            p = f"nodes[{name}].parameters.{pname}"
            item = mounted.get(pname)
            if pname not in params:
                spec = _dict(brick.data["parameters"][pname])
                if item is not None and not spec.get("required"):
                    out.append(f"{label}: {p}: missing (brick {brick.id} mounts "
                               f"{item.get('name')} into the nodes it lists)")
                continue
            value = params[pname]
            if not isinstance(value, dict):
                continue                  # reported with the node's parameters
            if item is not None:
                for other in by_name:
                    if other not in value:
                        out.append(f"{label}: {p}: node {other} is missing (the map lists "
                                   "every node of the topology)")
            for key, entry in value.items():
                ep = f"{p}.{key}"
                if key not in by_name:
                    out.append(f"{label}: {ep}: not a node of the topology")
                    continue
                target = bricks.get(key)
                if entry != "default":
                    if not (isinstance(entry, list) and entry
                            and all(isinstance(s, str) for s in entry)):
                        out.append(f"{label}: {ep}: {entry!r} is not default or a non-empty "
                                   "list of the node's brick's processes")
                    elif target is not None:
                        processes = [str(s) for s in target.data.get("processes") or []]
                        for service in entry:
                            if service not in processes:
                                out.append(f"{label}: {ep}: {service} is not a process of "
                                           f"brick {target.id} ({', '.join(processes)})")
                if item is not None and target is not None:
                    _check_receiver(key, target, brick, item, out)


def _check_receiver(node_name, target, mounting, item, out):
    """The receiving node's `receives` against the requirements of the
    mounting brick, at its pinned version (capture W1, item 5)."""
    label = "scenario.yaml"
    p = f"nodes[{node_name}]"
    what = f"brick {mounting.id} {mounting.version}'s {item.get('name')}"
    receives = target.data.get("receives")
    if not isinstance(receives, dict):
        out.append(f"{label}: {p}: brick {target.id} {target.version} declares no receives, "
                   f"but {what} is mounted into it")
        return
    requires = _dict(item.get("requires"))
    need, have = requires.get("s6_overlay"), receives.get("s6_overlay")
    if isinstance(need, str) and need and not (
            isinstance(have, str) and (have == need or have.startswith(need + "."))):
        out.append(f"{label}: {p}: brick {target.id} {target.version} receives s6-overlay "
                   f"{have}, but {what} requires {need}")
    commands = receives.get("commands") if isinstance(receives.get("commands"), list) else []
    needed = requires.get("commands") if isinstance(requires.get("commands"), list) else []
    lacking = [c for c in needed if c not in commands]
    if lacking:
        out.append(f"{label}: {p}: brick {target.id} {target.version} lacks command(s) "
                   f"{', '.join(map(str, lacking))}, which {what} requires")


# The web front's own paths, never a bastion's route (master spec 6.1, 6.10;
# capture W1 item 4 of specs/versions/v0.6/wave-log.md): the refusal's names
# and the front's paths, one list.
RESERVED_WEB_ROUTES = ("docs", "reports", "status", "console", "panel")   # v1.2: console, panel


def _check_web_routes(nodes, bricks, out, http=None):
    """web-routes parameters against the topology's web interfaces, and the
    web front's published port (v0.2 capture W1, item 3): a node whose brick
    has a web-routes parameter (the bastion) publishes it whatever its routes,
    the front running in every game (v0.4, D224). No third party's node or
    hostname is routed, but the hostname cold storage's read endpoint answers
    under, on port 8000 (master spec 7.3, spec D363; W4 item 1). Returns the
    route names."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    interfaces = {}                   # (node, port) -> provides entry with a web_path
    for node in nodes:
        brick = bricks.get(node.get("name"))
        provides = _dict((brick.data if brick else {}).get("interfaces")).get("provides")
        for iface in provides if isinstance(provides, list) else []:
            if isinstance(iface, dict) and "web_path" in iface and _is_port(iface.get("port")):
                interfaces[(node.get("name"), iface["port"])] = iface
    routed = {key: [] for key in interfaces}
    routes = set()
    for node in nodes:
        name = node.get("name")
        brick = bricks.get(name)
        if brick is None:
            continue
        shaped = _shaped(brick.data, "web-routes")
        for pname in shaped:
            p = f"nodes[{name}].parameters.{pname}"
            value = _node_parameter(node, brick.data, pname)
            if not isinstance(value, dict):
                continue                  # reported with the node's parameters
            for route, target in value.items():
                rp = f"{p}.{route}"
                routes.add(route)
                if not (isinstance(route, str) and NAME_RE.match(route)):
                    out.append(f"{label}: {rp}: {route!r} is not a valid route name "
                               "(lowercase letters, digits and hyphens)")
                elif route in RESERVED_WEB_ROUTES:
                    out.append(f"{label}: {rp}: {route} is a reserved route name: "
                               f"{', '.join(f'/{r}/' for r in RESERVED_WEB_ROUTES)} are the web "
                               "front's own paths (master spec 6.1, 6.10)")
                    continue
                m = ROUTE_TARGET_RE.match(target) if isinstance(target, str) else None
                if m is None:
                    out.append(f'{label}: {rp}: {target!r} is not "<node>:<port>"')
                    continue
                tnode, port = m.group(1), int(m.group(3))
                if http is not None and tnode in http.third_party_nodes:
                    out.append(f"{label}: {rp}: {tnode} is a third party's node: no third party "
                               "is on the bastion's routes (master spec 10.2, spec D363)")
                    continue
                if http is not None and tnode in http.aliases:
                    if tnode in http.consoles:
                        # The one exception: cold storage's console, its page
                        # and manifests, read only (master spec 7.3, D363).
                        if port != API_PORT:
                            out.append(f"{label}: {rp}: {tnode} is cold storage's hostname, "
                                       f"which answers on port {API_PORT}")
                        continue
                    out.append(f"{label}: {rp}: {tnode} is a third party's hostname (an alias on "
                               "the partners' api node): no third party is on the bastion's "
                               "routes but cold storage's console, the hostname its "
                               f"{CONSOLE_ENDPOINT} endpoint answers under (master spec 7.3, "
                               "10.2, spec D363)")
                    continue
                if tnode not in by_name:
                    out.append(f"{label}: {rp}: {tnode} is not a node")
                    continue
                if bricks.get(tnode) is None:
                    continue
                iface = interfaces.get((tnode, port))
                if iface is None:
                    out.append(f"{label}: {rp}: brick {bricks[tnode].id} of node {tnode} "
                               f"provides no web interface on port {port}")
                    continue
                routed[(tnode, port)].append(str(route))
                if iface.get("web_path") != f"/{route}/":
                    out.append(f"{label}: {rp}: {tnode}:{port} is served under "
                               f"{iface.get('web_path')}, not /{route}/")
        if shaped:
            ports = node.get("published_ports")
            ports = [x for x in ports if isinstance(x, dict)] if isinstance(ports, list) else []
            if not any(x.get("port") == WEB_FRONT_PORT
                       and x.get("default") == WEB_FRONT_PORT for x in ports):
                out.append(f"{label}: nodes[{name}].published_ports: no {{port: "
                           f"{WEB_FRONT_PORT}, default: {WEB_FRONT_PORT}}}, which the web "
                           "front needs (it runs in every game, routes or none)")
    for (tnode, port), names in routed.items():
        iface = interfaces[(tnode, port)]
        what = f"web interface {iface.get('name')} (port {port}, {iface.get('web_path')})"
        if not names:
            out.append(f"{label}: nodes[{tnode}]: {what} has no route in a web-routes "
                       "parameter")
        elif len(names) > 1:
            out.append(f"{label}: nodes[{tnode}]: {what} has {len(names)} routes "
                       f"({', '.join(sorted(names))}); one route per web interface")
    return routes


def _check_knobs(node, brick, sdir, out):
    label = "scenario.yaml"
    p = f"nodes[{node.get('name')}].knobs"
    knobs = node.get("knobs")
    if not isinstance(knobs, list):
        return
    brick_knobs = {k.get("setting"): k for k in brick.data.get("knobs") or []
                   if isinstance(k, dict)}
    seen = set()
    for knob in knobs:
        if not isinstance(knob, dict):
            continue
        setting = knob.get("setting")
        kp = f"{p}[{setting}]"
        if setting in seen:
            out.append(f"{label}: {kp}: duplicate entry")
        seen.add(setting)
        bknob = brick_knobs.get(setting)
        if bknob is None:
            out.append(f"{label}: {kp}: not a knob of brick {brick.id}")
            continue
        if "envelope" in knob:
            _check_envelope(knob["envelope"], bknob.get("envelope") or {},
                            f"{kp}.envelope", out)
        if "initial" in knob and knob["initial"] is not None:
            _check_initial(node, knob, bknob, sdir, kp, out)
    for setting in brick_knobs:
        if setting not in seen:
            out.append(f"{label}: {p}: no entry for the brick's knob {setting}")


def _bound(envelope, key):
    value = envelope.get(key)
    return None if value is None or value == "-" else value


def _check_envelope(env, benv, p, out):
    label = "scenario.yaml"
    if not isinstance(env, dict) or not env:
        out.append(f"{label}: {p}: empty (needs {{min, max}} or {{allowed: [..]}})")
        return
    if "allowed" in env:
        allowed = env["allowed"]
        if set(env) != {"allowed"} or not isinstance(allowed, list) or not allowed:
            out.append(f"{label}: {p}: an enum envelope is {{allowed: [..]}}, non-empty")
            return
        if "allowed" not in benv:
            out.append(f"{label}: {p}: an enum, where the brick's envelope is a range")
            return
        for value in allowed:
            if not any(pg_equal(value, b) for b in benv["allowed"]):
                out.append(f"{label}: {p}: allowed value {value} widens the brick's envelope")
        return
    if set(env) - {"min", "max"} or _bound(env, "min") is None and _bound(env, "max") is None:
        out.append(f"{label}: {p}: a range envelope is {{min, max}}")
        return
    if "allowed" in benv:
        out.append(f"{label}: {p}: a range, where the brick's envelope is an enum")
        return
    for key, wider in (("min", -1), ("max", 1)):
        theirs, ours = _bound(benv, key), _bound(env, key)
        if theirs is None:
            continue
        if ours is None:
            out.append(f"{label}: {p}: no {key} widens the brick's {key} {theirs}")
            continue
        try:
            if pg_compare(ours, theirs) == wider:
                out.append(f"{label}: {p}: {key} {ours} widens the brick's {key} {theirs}")
        except ValueError:
            out.append(f"{label}: {p}: {key} {ours} cannot be compared with the brick's "
                       f"{key} {theirs}")
    lo, hi = _bound(env, "min"), _bound(env, "max")
    if lo is not None and hi is not None:
        try:
            if pg_compare(lo, hi) > 0:
                out.append(f"{label}: {p}: min {lo} is above max {hi}")
        except ValueError:
            out.append(f"{label}: {p}: min {lo} and max {hi} cannot be compared")


def _check_initial(node, knob, bknob, sdir, kp, out):
    seed_name = Path(str(bknob.get("file", ""))).name
    rel = (node.get("seed_files") or {}).get(seed_name)
    path = _inside(sdir, rel) if rel else None
    if path is None or not path.is_file():
        return                       # reported with the seed files, or not a seeded file
    settings = read_conf_settings(path.read_text(encoding="utf-8"))
    setting = str(knob["setting"]).lower()
    initial = knob["initial"]
    if setting in settings:
        if not pg_equal(initial, settings[setting]):
            out.append(f"scenario.yaml: {kp}.initial: {initial} does not match the seed file "
                       f"{rel} ({settings[setting]})")
    elif not pg_equal(initial, bknob.get("default")):
        out.append(f"scenario.yaml: {kp}.initial: {initial}, but the seed file {rel} does not "
                   f"set it (its default is the brick's {bknob.get('default')})")


def _check_faults(data, nodes, bricks, sdir, catalog_root, out):
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    faults = {}
    ids = []
    for inst in data.get("fault_instances") or []:
        if not isinstance(inst, dict):
            continue
        iid = inst.get("id")
        p = f"fault_instances[{iid}]"
        if iid in ids:
            out.append(f"{label}: {p}: duplicate instance id")
        ids.append(iid)
        if inst.get("visibility") not in (None, "known", "hidden"):
            out.append(f"{label}: {p}.visibility: {inst['visibility']} is not known or hidden")
        ref = inst.get("fault")
        if not isinstance(ref, dict) or "id" not in ref or "version" not in ref:
            continue
        fault, problem, missing = find_definition("fault", ref["id"], ref["version"],
                                                  sdir, catalog_root)
        out.extend(m for m in missing if m not in out)
        if problem:
            out.append(f"{label}: {p}.fault: {problem}")
        if fault is None:
            continue
        faults[iid] = fault
        target = inst.get("node")
        if target is not None and target not in by_name:
            out.append(f"{label}: {p}.node: {target} is not a node")
        brick = bricks.get(target)
        if brick is not None:
            if not _applies_to_brick(fault, brick):
                out.append(f"{label}: {p}.node: {target} runs {_not_applying(fault, brick)}")
            injection = fault.data.get("injection") or {}
            seeds = (brick.data.get("seed") or {}).get("files") or []
            for change in injection.get("seed_changes") or []:
                if isinstance(change, dict) and change.get("file") == DATA_SEED_CHANGE:
                    if not _dict(by_name[target].get("data")).get("file"):
                        out.append(f"{label}: {p}: fault {fault.id} changes {DATA_SEED_CHANGE}, "
                                   f"the node's data file, but node {target} has none (no "
                                   "data.file; v0.4 master spec 6.3, spec D226)")
                elif isinstance(change, dict) and change.get("file") not in seeds:
                    out.append(f"{label}: {p}: fault {fault.id} changes {change.get('file')}, "
                               f"not a seed file of brick {brick.id}")
                elif isinstance(change, dict) and change.get("file") in seed_optional(brick.data) \
                        and change.get("file") not in _dict(by_name[target].get("seed_files")) \
                        and not (change.get("file") == REGISTER_SEED_FILE
                                 and _dict(data.get("governance")).get("register")):
                    # a register fault left unmapped is the register's absence (T305),
                    # which _check_data_register holds to the answer key's {absent: true}
                    out.append(f"{label}: {p}: fault {fault.id} changes {change.get('file')}, "
                               f"which node {target} does not seed (an optional seed file of "
                               f"brick {brick.id}; v0.4 capture W1 item 1)")
            _check_parameter_fault(inst, fault, brick, by_name, p, out)
            _check_report_evidence(fault, brick, p, out)
        params = inst.get("parameters") or {}
        fparams = fault.data.get("parameters") or {}
        if isinstance(params, dict):
            for pname, spec in fparams.items():
                if isinstance(spec, dict) and spec.get("required") and pname not in params:
                    out.append(f"{label}: {p}.parameters.{pname}: missing (required by fault "
                               f"{fault.id})")
            for pname, value in params.items():
                if pname not in fparams:
                    out.append(f"{label}: {p}.parameters.{pname}: not a parameter of fault "
                               f"{fault.id}")
                _check_param_value(value, f"{p}.parameters.{pname}", label, out)
        _check_script_nodes(inst, fault, by_name, bricks, p, out)
    return faults


def _applies_to_brick(fault, brick):
    """Whether the fault's applies_to names the brick at its version, and
    the node's engine is in the entry's engines: range (master spec 5.4)."""
    return _applies_to_problem(fault, brick) is None


def _applies_to_problem(fault, brick):
    """None when the fault applies to the node's brick; "version" when no
    applies_to entry names the brick at its version; "engine" when one does
    but the node's engine is outside its range."""
    applies = _dict(fault.data.get("applies_to")).get("bricks")
    named = [a for a in (applies if isinstance(applies, list) else [])
             if isinstance(a, dict) and a.get("id") == brick.id
             and brick.version in [str(v) for v in a.get("versions") or []]]
    if not named:
        return "version"
    if not any(engine_in_range(brick.engine, a.get("engines")) for a in named):
        return "engine"
    return None


def _not_applying(fault, brick):
    """The end of a refusal: why the fault does not apply to the brick."""
    if _applies_to_problem(fault, brick) == "engine":
        ranges = [a.get("engines") for a in _dict(fault.data.get("applies_to")).get("bricks")
                  if isinstance(a, dict) and a.get("id") == brick.id]
        return (f"{brick.id} {brick.version} on engine {brick.engine}, outside fault "
                f"{fault.id}'s engines ({', '.join(str(r) for r in ranges if r is not None)}; "
                "master spec 5.4)")
    return f"{brick.id} {brick.version}, which fault {fault.id} does not apply to"


def script_node(item, inst, fault):
    """The node a state fault's script item runs on for an instance: the
    instance's node for a bare path; for `{script, on}`, the value of the
    parameter `on` names in the instance (else its default), or None."""
    on = script_on(item)
    if on is None:
        return inst.get("node")
    value = _dict(inst.get("parameters")).get(on)
    if value is None:
        value = _dict(_dict(fault.data.get("parameters")).get(on)).get("default")
    return value


def check_node(inst, fault):
    """The node a fault's sealed check runs on for an instance: the
    instance's node, or the one its `sealed_check.on` parameter names
    (capture W3 §10.6, spec D715), or None when that is unset."""
    return script_node(_dict(fault.data.get("sealed_check")), inst, fault)


def _check_script_nodes(inst, fault, by_name, bricks, p, out):
    """A script run on another node (W5 Preflight corrections item 1 (a),
    spec D459), and a sealed check run on another node (capture W3 §10.6,
    spec D715): its parameter's value names a node of the topology whose
    brick the fault's applies_to names."""
    label = "scenario.yaml"
    injection = _dict(fault.data.get("injection"))
    scripts = injection.get("scripts")
    items = []
    if injection.get("kind") == "state" and isinstance(scripts, list):
        items = [(item, script_path(item)) for item in scripts]
    sealed = _dict(fault.data.get("sealed_check"))
    if "on" in sealed:
        items.append((sealed, "its sealed check"))
    for item, what in items:
        on = script_on(item)
        if not isinstance(on, str):
            continue
        node = script_node(item, inst, fault)
        where = f"{label}: {p}.parameters.{on}"
        if node is None:
            continue                     # a required parameter left unset: reported above
        if not isinstance(node, str) or node not in by_name:
            out.append(f"{where}: {node} is not a node of the topology (fault {fault.id} runs "
                       f"{what} on it)")
            continue
        brick = bricks.get(node)
        if brick is not None and not _applies_to_brick(fault, brick):
            out.append(f"{where}: {node} runs {_not_applying(fault, brick)} (it runs {what} "
                       "there; applies_to names every brick a script runs on)")


def _check_report_evidence(fault, brick, p, out):
    """A fault's report:<tool> evidence names a tool its target node's brick
    ships, at its pinned version (master spec 6.3, D145; W1 item 2)."""
    tools = brick.data.get("report_tools")
    tools = [str(t) for t in tools] if isinstance(tools, list) else []
    evidence = fault.data.get("evidence")
    for i, item in enumerate(evidence if isinstance(evidence, list) else []):
        where = _dict(item).get("where")
        kind, _, tool = where.partition(":") if isinstance(where, str) else ("", "", "")
        if kind == "report" and REPORT_TOOL_RE.match(tool) and tool not in tools:
            out.append(f"scenario.yaml: {p}: fault {fault.id}'s evidence[{i}] reads {where}, but "
                       f"brick {brick.id} {brick.version} ships no {tool} (report_tools: "
                       f"{', '.join(tools) or 'none'})")


def _check_parameter_fault(inst, fault, brick, by_name, p, out):
    """A parameter fault against its target node's brick, as seed changes are
    checked, and a fault about mounted material (capture W1, item 8; master
    spec 6.4)."""
    label = "scenario.yaml"
    injection = _dict(fault.data.get("injection"))
    changes = injection.get("parameter_changes")
    if injection.get("kind") != "parameter" or not isinstance(changes, list):
        return
    changes = [c for c in changes if isinstance(c, dict)]
    bparams = _dict(brick.data.get("parameters"))
    for change in changes:
        pname, op = change.get("parameter"), change.get("op")
        if pname not in bparams:
            out.append(f"{label}: {p}: fault {fault.id} changes parameter {pname}, not a "
                       f"parameter of brick {brick.id}")
            continue
        shape = _dict(bparams[pname]).get("shape")
        if op == "set" and shape is not None:
            out.append(f"{label}: {p}: fault {fault.id} sets {pname}, a {shape} parameter of "
                       f"brick {brick.id} (set takes a scalar parameter)")
        elif op == "remove-entry" and shape is None:
            out.append(f"{label}: {p}: fault {fault.id} removes an entry of {pname}, a scalar "
                       f"parameter of brick {brick.id}")
        elif op == "remove-from-entry" and shape != "node-map":
            out.append(f"{label}: {p}: fault {fault.id} removes an item from an entry of "
                       f"{pname}, not a node-map parameter of brick {brick.id}")
    mounted = {item.get("parameter") for item in mounted_items(brick.data)}
    if not any(c.get("parameter") in mounted for c in changes):
        return
    applies = _dict(fault.data.get("applies_to")).get("bricks")
    ids = [str(_dict(a).get("id")) for a in applies] if isinstance(applies, list) else []
    if ids != [brick.id]:
        out.append(f"{label}: {p}: fault {fault.id} is about material brick {brick.id} mounts, "
                   f"so its applies_to names only {brick.id} (it names {', '.join(ids)})")
    spec = _dict(fault.data.get("parameters")).get("node")
    if not (isinstance(spec, dict) and spec.get("required")):
        out.append(f"{label}: {p}: fault {fault.id} is about mounted material, so it needs a "
                   "required parameter node, the affected node")
    node = _dict(inst.get("parameters")).get("node", _dict(spec).get("default"))
    if node is not None and node not in by_name:
        out.append(f"{label}: {p}.parameters.node: {node} is not a node of the topology")


def _check_issues(data, nodes, bricks, faults, expectations, out, false_alarms=frozenset(),
                  change_issues=frozenset()):
    """Issues against the fault instances. From v1.2 (master spec 7.1) an
    issue may expect change; an issue an answer key's change names (a
    change, or a plan-only propose) covers the traps it meets, zero or
    more, which it does not resolve by their own kinds."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    instances = {i.get("id"): i for i in data.get("fault_instances") or []
                 if isinstance(i, dict)}
    covered = set()
    for issue in data.get("issues") or []:
        if not isinstance(issue, dict):
            continue
        p = f"issues[{issue.get('id')}]"
        expected = issue.get("expected_resolution")
        change = issue.get("id") in change_issues
        if expected is not None and expected not in RESOLUTION_KINDS:
            out.append(f"{label}: {p}.expected_resolution: {expected} is not one of "
                       f"{', '.join(RESOLUTION_KINDS)}")
        if expected == CHANGE_RESOLUTION and not change:
            out.append(f"{label}: {p}.expected_resolution: change, but no change entry of "
                       "gm/answer-key.yaml's changes: names the issue (master spec 7.1)")
        if issue.get("covers") == [] and not change:
            _check_false_alarm_issue(issue, p, false_alarms, out)
        covers = issue.get("covers") if isinstance(issue.get("covers"), list) else []
        if covers and all(iid in expectations for iid in covers) and not change \
                and expected in RESOLUTION_KINDS and expected not in EXPECTATION_RESOLUTIONS:
            out.append(f"{label}: {p}.expected_resolution: {expected}, but the issue covers "
                       f"only tooling expectations ({' or '.join(EXPECTATION_RESOLUTIONS)})")
        for iid in covers:
            covered.add(iid)
            if iid in expectations:
                continue
            if iid not in instances:
                out.append(f"{label}: {p}.covers: {iid} is not a fault instance or a tooling "
                           "expectation")
                continue
            fault = faults.get(iid)
            node = by_name.get(instances[iid].get("node")) or {}
            if fault is None or expected not in FAULT_RESOLUTION_KINDS or change:
                continue
            policies = [r.get("write_policies") or [] for r in fault.data.get("resolutions") or []
                        if isinstance(r, dict) and r.get("kind") == expected]
            policy = node.get("write_policy")
            brick = bricks.get(node.get("name"))
            if expected == "fix" and brick is not None:
                policy = fix_policy(node, brick.data, fault.data)
            if not policies:
                out.append(f"{label}: {p}.expected_resolution: {expected} is not a resolution "
                           f"fault {fault.id} lists ({iid})")
            elif not any(policy in pol for pol in policies):
                where = ""
                if expected == "fix" and policy != "fixable" and \
                        _dict(fault.data.get("injection")).get("kind") == "seed-file":
                    where = (" for the file(s) the fault changes (no write_overrides entry "
                             "makes them fixable)")
                out.append(f"{label}: {p}.expected_resolution: {expected} is not possible "
                           f"under node {node.get('name')}'s write policy "
                           f"{policy}{where} ({iid})")
    for iid, inst in instances.items():
        visibility = inst.get("visibility")
        if visibility == "known" and iid not in covered:
            out.append(f"{label}: fault_instances[{iid}].visibility: known, but no issue "
                       "covers it")
        elif visibility == "hidden" and iid in covered:
            out.append(f"{label}: fault_instances[{iid}].visibility: hidden, but an issue "
                       "covers it")


def _check_answer_key(data, nodes, bricks, faults, routes, sdir, out):
    label = "gm/answer-key.yaml"
    if not (sdir / label).is_file():
        return None                  # listed with the missing files
    key = _load_yaml(sdir / label, label, out)
    if key is None:
        return None
    check_against_schema(key, template_schema("answer-key.yaml"), label, out=out)
    placeholders(key, label, out=out)
    if not isinstance(key, dict):
        return None
    meta = key.get("scenario") or {}
    for field_name in ("id", "version"):
        if field_name in meta and str(meta[field_name]) != str(data.get(field_name)):
            out.append(f"{label}: scenario.{field_name}: {meta[field_name]} differs from "
                       f"scenario.yaml's {data.get(field_name)}")
    notes = key.get("notes")
    if isinstance(notes, str):
        path = _inside(sdir, notes)
        if path is None or not path.is_file():
            out.append(f"{notes}: missing file ({label} notes)")
    instances = {i.get("id"): i for i in data.get("fault_instances") or []
                 if isinstance(i, dict)}
    by_name = {n.get("name"): n for n in nodes}
    entries = [e for e in key.get("instances") or [] if isinstance(e, dict)]
    seen = [e.get("instance") for e in entries]
    for iid in instances:
        if seen.count(iid) == 0:
            out.append(f"{label}: instances: no entry for fault instance {iid}")
        elif seen.count(iid) > 1:
            out.append(f"{label}: instances[{iid}]: more than one entry")
    for iid in seen:
        if iid not in instances:
            out.append(f"{label}: instances[{iid}]: not a fault instance of scenario.yaml")
    for entry in entries:
        iid = entry.get("instance")
        fault = faults.get(iid)
        if fault is None:
            continue
        expected = {i.get("expected_resolution") for i in data.get("issues") or []
                    if isinstance(i, dict) and iid in (i.get("covers") or [])}
        kinds = _resolution_kinds(fault.data)
        node = by_name.get(instances[iid].get("node")) or {}
        fixable = node.get("write_policy") == "fixable"
        brick = bricks.get(node.get("name"))
        file_fixable = fixable or (brick is not None
                                   and fix_policy(node, brick.data, fault.data) == "fixable")
        acceptable = entry.get("acceptable") or {}
        needs = {"proposal": "propose" in expected or "propose" in kinds,
                 "fix": "fix" in expected or ("fix" in kinds and file_fixable),
                 "improvement": "improve" in expected or ("improve" in kinds and fixable)}
        for name, needed in needs.items():
            if needed and not acceptable.get(name):
                out.append(f"{label}: instances[{iid}].acceptable.{name}: missing")
        _check_behavioural(entry, fault, label, out)
        _check_provider_answer_key(entry, fault, needs["fix"], label, out)
        _check_register_diff(entry, fault, out)
        _check_overview_diff(entry, fault, out)
    for entry in entries:
        evidence = entry.get("evidence")
        for i, item in enumerate(evidence if isinstance(evidence, list) else []):
            if isinstance(item, dict) and "where" in item:
                _check_where(item["where"], nodes, routes,
                             f"instances[{entry.get('instance')}].evidence[{i}].where", out)
    _check_expectations(key.get("tooling_expectations"), instances, out)
    _check_false_alarms(key, data, nodes, routes, out)
    return key


def _check_behavioural(entry, fault, label, out):
    """A sealed check's judges, window and threshold (v0.3 master spec 6.2,
    11, its capture W1 item 4; v0.4 master spec 6.2, 12, capture W1 item 2).
    A behavioural check: window and threshold, exactly when the fault's
    sealed_check.behavioural is true; the window a duration, the threshold a
    number. A check judging runs or triggers: judges, the fault's, and a
    threshold, a non-negative integer; no window."""
    p = f"{label}: instances[{entry.get('instance')}].sealed_check"
    sealed = _dict(entry.get("sealed_check"))
    judges = fault_judges(fault.data)
    if judges is not None:
        if "judges" not in sealed:
            out.append(f"{p}.judges: missing (fault {fault.id}'s sealed check judges {judges})")
        elif sealed["judges"] != judges:
            out.append(f"{p}.judges: {sealed['judges']}, but fault {fault.id}'s sealed check "
                       f"judges {judges}")
        if "threshold" not in sealed:
            out.append(f"{p}.threshold: missing (fault {fault.id}'s sealed check judges "
                       f"{judges}: the violations tolerated)")
        elif not (_is_int(sealed["threshold"]) and sealed["threshold"] >= 0):
            out.append(f"{p}.threshold: {sealed['threshold']!r} is not a non-negative integer "
                       "(the violations tolerated)")
        if "window" in sealed:
            out.append(f"{p}.window: fault {fault.id}'s sealed check judges {judges}, which "
                       "takes no window (master spec 6.2)")
        return
    if "judges" in sealed:
        out.append(f"{p}.judges: fault {fault.id}'s sealed check judges no runs or triggers (no "
                   "sealed_check.judges), so it takes no judges")
    behavioural = is_behavioural(fault.data)
    for key in ("window", "threshold"):
        if behavioural and key not in sealed:
            out.append(f"{p}.{key}: missing (fault {fault.id}'s sealed check is behavioural)")
        elif not behavioural and key in sealed:
            out.append(f"{p}.{key}: fault {fault.id}'s sealed check is not behavioural (no "
                       "sealed_check.behavioural: true), so it takes no window or threshold")
    if "window" in sealed:
        try:
            parse_duration(sealed["window"])
        except ValueError as exc:
            out.append(f"{p}.window: {exc}")
    if "threshold" in sealed and not _is_number(sealed["threshold"]):
        out.append(f"{p}.threshold: {sealed['threshold']!r} is not a number")


def _check_where(where, nodes, routes, p, out):
    """Where answer-key evidence is run (capture W1, item 9; spec D101)."""
    label = "gm/answer-key.yaml"
    names = {n.get("name") for n in nodes}
    bastions = {n.get("name") for n in nodes if n.get("role") == "bastion"}
    kind, _, name = where.partition(":") if isinstance(where, str) else (None, "", "")
    if where == "bastion":
        return
    if kind == "node" and name:
        if name in bastions:
            out.append(f"{label}: {p}: {where} is the bastion; write bastion")
        elif name not in names:
            out.append(f"{label}: {p}: {where}: {name} is not a node of the topology")
    elif kind == "ui" and name:
        if name not in routes:
            out.append(f"{label}: {p}: {where}: {name} is not a route of the topology's "
                       "web-routes parameter")
    elif kind == "report" and name:
        if not REPORT_TOOL_RE.match(name):
            out.append(f"{label}: {p}: {where}: the tool is written in lowercase "
                       "(report:pgbadger)")
    elif kind == "console" and name:
        problem = _console_page_problem(name, nodes)
        if problem:
            out.append(f"{label}: {p}: {where}: {problem}")
    else:
        out.append(f"{label}: {p}: {where!r} is not bastion, node:<name>, ui:<name>, "
                   "report:<tool> or console:<page>")


def _check_expectations(expectations, instances, out):
    """Tooling expectations (capture W1, item 10): ids unique across fault
    instance ids and expectation ids; no visibility, no sealed check."""
    label = "gm/answer-key.yaml"
    seen = set()
    for item in expectations if isinstance(expectations, list) else []:
        if not isinstance(item, dict):
            continue
        tid = item.get("id")
        p = f"tooling_expectations[{tid}]"
        if tid in instances:
            out.append(f"{label}: {p}.id: {tid} is also a fault instance id")
        elif tid in seen:
            out.append(f"{label}: {p}.id: duplicate expectation id")
        seen.add(tid)
        for key in ("visibility", "sealed_check"):
            if key in item:
                out.append(f"{label}: {p}.{key}: a tooling expectation has no "
                           f"{key.replace('_', ' ')}")


def _check_false_alarm_issue(issue, p, false_alarms, out):
    """An issue covering nothing is a false alarm (W5 Preflight corrections
    item 1 (c), spec D459): it expects report, and the answer key's
    false_alarms: lists it."""
    label = "scenario.yaml"
    expected = issue.get("expected_resolution")
    if expected is not None and expected != FALSE_ALARM_RESOLUTION:
        out.append(f"{label}: {p}.expected_resolution: {expected}, but the issue covers nothing "
                   f"(covers: []), a false alarm, which expects {FALSE_ALARM_RESOLUTION}")
    if issue.get("id") not in false_alarms:
        out.append(f"{label}: {p}.covers: [], but gm/answer-key.yaml's false_alarms: has no "
                   "entry for it (an issue covering no fault instance or expectation is a false "
                   "alarm, listed there)")


def false_alarm_ids(answer_key):
    """The issue ids an answer key's false_alarms: lists."""
    items = _dict(answer_key).get("false_alarms")
    return {i.get("issue") for i in items if isinstance(i, dict)} \
        if isinstance(items, list) else set()


def _check_false_alarms(key, data, nodes, routes, out):
    """The answer key's false_alarms: (W5 Preflight corrections item 1 (c),
    spec D459): each entry an issue of scenario.yaml covering nothing, once;
    its evidence as an instance's. A false alarm counts in no score and no
    cap: it is no fault instance."""
    label = "gm/answer-key.yaml"
    items = key.get("false_alarms")
    issues = {i.get("id"): i for i in data.get("issues") or [] if isinstance(i, dict)}
    seen = []
    for i, entry in enumerate(items if isinstance(items, list) else []):
        if not isinstance(entry, dict):
            continue
        iid = entry.get("issue")
        p = f"false_alarms[{_item_label(entry, i)}]"
        if iid in seen:
            out.append(f"{label}: {p}: more than one entry for issue {iid}")
        seen.append(iid)
        if iid is None:
            pass                         # reported against the template
        elif iid not in issues:
            out.append(f"{label}: {p}.issue: {iid} is not an issue of scenario.yaml")
        elif issues[iid].get("covers") != []:
            out.append(f"{label}: {p}.issue: issue {iid} covers "
                       f"{issues[iid].get('covers')!r}: a false alarm covers nothing "
                       "(covers: [])")
        evidence = entry.get("evidence")
        for j, item in enumerate(evidence if isinstance(evidence, list) else []):
            if isinstance(item, dict) and "where" in item:
                _check_where(item["where"], nodes, routes, f"{p}.evidence[{j}].where", out)


def expectation_ids(answer_key):
    """The ids of an answer key's tooling expectations."""
    items = _dict(answer_key).get("tooling_expectations")
    return {i.get("id") for i in items if isinstance(i, dict)} \
        if isinstance(items, list) else set()


def _check_aging(data, nodes, out):
    """`aging:` (master spec 6.1, 8; D150, D157, D158): required with a
    scheduler node, refused without one. Returns aging.minimum in seconds,
    or None when absent or not a duration."""
    label = "scenario.yaml"
    scheduler = [str(n.get("name")) for n in nodes if is_scheduler_node(n)]
    if not scheduler:
        if "aging" in data:
            out.append(f"{label}: aging: a scenario with no scheduler node does not age, so it "
                       "has no aging: (master spec 6.1, D157, D158)")
        return None
    if "aging" not in data:
        out.append(f"{label}: aging: missing (required with scheduler node(s) "
                   f"{', '.join(scheduler)}; master spec 6.1, D157)")
        return None
    aging = _dict(data.get("aging"))
    minimum = None
    if "minimum" in aging:
        try:
            minimum = parse_duration(aging["minimum"])
        except ValueError as exc:
            out.append(f"{label}: aging.minimum: {exc}")
        else:
            if minimum < MIN_AGING_SECONDS:
                out.append(f"{label}: aging.minimum: {aging['minimum']} is less than 8h (master "
                           "spec 6.1, D150)")
    at = aging.get("handover_at")
    if "handover_at" in aging and not (isinstance(at, str) and HANDOVER_AT_RE.match(at)):
        hint = " (unquoted, YAML reads HH:MM as a number)" if _is_int(at) else ""
        out.append(f'{label}: aging.handover_at: {at!r} is not a quoted "HH:00", 24-hour, '
                   f"minutes 00{hint}")
    return minimum


def _check_difficulty(data, out, changes=0):
    """`difficulty:` (master spec 6.1, 15.1): the score equals the number of
    fault instances, plus, from v1.2, three per change of the answer key
    (v1.2 master spec 7.3); the level, when given, is easy, normal or hard."""
    label = "scenario.yaml"
    difficulty = data.get("difficulty")
    if not isinstance(difficulty, dict):
        return                           # reported against the template
    instances = data.get("fault_instances")
    count = len(instances) if isinstance(instances, list) else 0
    total = count + CHANGE_DIFFICULTY * changes
    score = difficulty.get("score")
    if "score" in difficulty and score is not None:
        if not _is_int(score):
            out.append(f"{label}: difficulty.score: {score!r} is not an integer")
        elif score != total and not changes:
            out.append(f"{label}: difficulty.score: {score}, but the scenario has {count} fault "
                       "instance(s), each worth 1")
        elif score != total:
            out.append(f"{label}: difficulty.score: {score}, but the scenario has {count} fault "
                       f"instance(s), each worth 1, and {changes} change(s), each worth "
                       f"{CHANGE_DIFFICULTY}: {total} (v1.2 master spec 7.3)")
    if "level" in difficulty and difficulty["level"] not in DIFFICULTY_LEVELS:
        out.append(f"{label}: difficulty.level: {difficulty['level']} is not one of "
                   f"{', '.join(DIFFICULTY_LEVELS)}")


def _check_planting(data, faults, scheduled, minimum, out):
    """Each fault instance's planting moment and aging minimum (master spec
    6.1; W1 item 1; D158, D160). Without scheduler nodes every instance is
    planted at T0 and the definitions' minima are not counted."""
    label = "scenario.yaml"
    for inst in data.get("fault_instances") or []:
        if not isinstance(inst, dict):
            continue
        iid = inst.get("id")
        p = f"{label}: fault_instances[{iid}]"
        fault = faults.get(iid)
        hours = None
        if "plant_at" in inst:
            plant_at = inst["plant_at"]
            m = HANDOVER_MOMENT_RE.match(plant_at) if isinstance(plant_at, str) else None
            if m is not None:
                hours = int(m.group(1))
            elif plant_at != "T0":
                out.append(f"{p}.plant_at: {plant_at!r} is not T0 or handover-<N>h (N a whole "
                           "number of hours, at least 1: never at or after hand-over)")
        if not scheduled:
            if hours is not None:
                out.append(f"{p}.plant_at: {inst['plant_at']}, but a scenario with no scheduler "
                           "node plants every fault at T0 (D158)")
            if "aging_minimum" in inst:
                out.append(f"{p}.aging_minimum: a scenario with no scheduler node does not age, "
                           "so an instance has no aging minimum (D158)")
            continue
        own = fault_aging_minimum(fault.data) if fault is not None else None
        if "aging_minimum" in inst:
            try:
                raised = parse_duration(inst["aging_minimum"])
            except ValueError as exc:
                out.append(f"{p}.aging_minimum: {exc}")
                own = None
            else:
                if own is not None and raised < own:
                    out.append(f"{p}.aging_minimum: {inst['aging_minimum']} is less than fault "
                               f"{fault.id}'s aging.minimum {fault.data['aging']['minimum']}")
                own = raised
        if hours is not None:
            kind = _dict(fault.data.get("injection")).get("kind") if fault is not None else None
            if fault is not None and kind != "state":
                out.append(f"{p}.plant_at: {inst['plant_at']}, but fault {fault.id} is a {kind} "
                           "fault, planted at render: only a state fault is planted after T0 "
                           "(master spec 6.1)")
            if minimum is not None and hours * 3600 > minimum:
                out.append(f"{p}.plant_at: {inst['plant_at']} is further before hand-over than "
                           f"aging.minimum {data['aging']['minimum']}")
            if own is not None and own > hours * 3600:
                out.append(f"{p}.plant_at: {inst['plant_at']} leaves less than the instance's own "
                           f"aging minimum {_own_minimum_text(inst, fault)} before hand-over")
        elif minimum is not None and own is not None and own > minimum:
            out.append(f"{p}: aging.minimum {data['aging']['minimum']} does not cover it: planted "
                       f"at T0, its own aging minimum is {_own_minimum_text(inst, fault)}")


def _own_minimum_text(inst, fault):
    if "aging_minimum" in inst:
        return str(inst["aging_minimum"])
    return str(_dict(fault.data.get("aging")).get("minimum"))


def _seed_path(node, sdir, fname):
    """The scenario file a node's seed_files maps `fname` to, when it exists."""
    rel = _dict(node.get("seed_files")).get(fname)
    path = _inside(sdir, rel) if isinstance(rel, str) else None
    return (rel, path) if path is not None and path.is_file() else (rel, None)


def _check_customer_timezone(nodes, scheduled, sdir, out):
    """{{customer_timezone}} in the files render fills: the bastion's seed
    files (the starter pack, the story included) and, from v0.4, a
    `postgres` node's seed postgresql.conf (cron.timezone; a scheduler
    node's seed files need no rule, the node itself making the scenario
    age): refused with no scheduler node (master spec 6.1, 8.5, D158; v0.3
    W1 item 1, v0.4 W1 item 0)."""
    if scheduled:
        return
    for node in nodes:
        if node.get("role") == "bastion":
            fnames = list(_dict(node.get("seed_files")))
        elif _dict(node.get("brick")).get("id") == POSTGRES_BRICK:
            fnames = [POSTGRESQL_CONF]
        else:
            continue
        for fname in fnames:
            rel, path = _seed_path(node, sdir, fname)
            if path is None:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if CUSTOMER_TIMEZONE in text:
                out.append(f"{rel}: {CUSTOMER_TIMEZONE}: a scenario with no scheduler node has "
                           "no customer's time zone; its times stay UTC (master spec 6.1, D158)")


def _check_retention(data, nodes, bricks, faults, scheduled, minimum, sdir, out):
    """A prometheus node's retention by time covers aging.minimum plus four
    hours (four hours with no aging), unless a fault planted on it is about
    retention (master spec 6.1; W1 item 2, family: retention)."""
    if scheduled and minimum is None:
        return                           # aging reported missing or wrong
    need = (minimum or 0) + RETENTION_MARGIN_SECONDS
    what = (f"aging.minimum {data['aging']['minimum']} plus 4h" if scheduled
            else "4h (the game, with no aging)")
    for node in nodes:
        brick = bricks.get(node.get("name"))
        if brick is None or brick.id != "prometheus":
            continue
        about_retention = any(
            isinstance(i, dict) and i.get("node") == node.get("name") and i.get("id") in faults
            and faults[i.get("id")].data.get("family") == RETENTION_FAMILY
            for i in data.get("fault_instances") or [])
        rel, path = _seed_path(node, sdir, "prometheus.yml")
        if path is None or about_retention:
            continue
        conf = _load_yaml(path, rel, out)
        retention = _dict(_dict(_dict(_dict(conf).get("storage")).get("tsdb")).get("retention"))
        p = f"{rel}: storage.tsdb.retention.time"
        if "time" not in retention:
            out.append(f"{p}: missing (node {node.get('name')}'s retention by time covers {what}; "
                       "master spec 6.1)")
            continue
        try:
            seconds = parse_prometheus_duration(retention["time"])
        except ValueError as exc:
            out.append(f"{p}: {exc}")
            continue
        if seconds < need:
            out.append(f"{p}: {retention['time']} is less than {what} (node {node.get('name')}; "
                       "master spec 6.1), and no fault planted there is about retention")


def _hba_lines(text):
    """(line number, fields) of each pg_hba.conf rule."""
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split("#", 1)[0].split()
        if fields:
            yield number, fields


def _check_postgres_seeds(nodes, bricks, sdir, out):
    """A postgres node's seed (master spec 7.3; W1 item 8; D164, D171): a
    local replication connection for postgres by peer or trust (the
    hand-over snapshot's pg_basebackup), replication left on in the
    settings, and a local line admitting gm_check by password or trust
    before any line refusing it. On a managed-db server (v1.3 master spec
    6.2, 6.4; capture W1 §1.2): no network line naming replication, and no
    log_min_messages above log when the parameter set turns the replication
    switch on."""
    for node in nodes:
        brick = bricks.get(node.get("name"))
        if brick is None or brick.id != "postgres":
            continue
        provider = node.get("provider") if is_server(node) else None
        managed = isinstance(provider, dict) and provider.get("kind") == MANAGED_DB
        rel, path = _seed_path(node, sdir, "pg_hba.conf")
        if path is not None:
            lines = list(_hba_lines(path.read_text(encoding="utf-8")))
            _check_hba(rel, lines, out)
            if managed:
                _check_managed_hba(rel, lines, out)
        rel, path = _seed_path(node, sdir, "postgresql.conf")
        if path is not None:
            settings = read_conf_settings(path.read_text(encoding="utf-8"))
            level = settings.get("log_min_messages")
            if managed and level is not None and parameter_set_switch_on(provider):
                problem = log_min_messages_problem(level)
                if problem:
                    out.append(f"{rel}: log_min_messages: {problem}, and the parameter set turns "
                               "the replication switch on (v1.3 master spec 6.4)")
            senders = settings.get("max_wal_senders")
            if senders is not None and pg_value(senders) == ("num", 0.0):
                out.append(f"{rel}: max_wal_senders: 0 refuses the hand-over snapshot's "
                           "pg_basebackup (master spec 7.3)")
            level = settings.get("wal_level")
            if level is not None and pg_value(level) == ("text", "minimal"):
                out.append(f"{rel}: wal_level: minimal refuses the hand-over snapshot's "
                           "pg_basebackup (master spec 7.3)")


HBA_NETWORK_TYPES = ("host", "hostssl", "hostnossl")


def _check_managed_hba(rel, lines, out):
    """A managed server's seed pg_hba.conf: no network line naming
    replication (v1.3 master spec 6.2; capture W1 §1.2)."""
    for n, f in lines:
        if f[0] in HBA_NETWORK_TYPES and len(f) >= 2 and "replication" in f[1].split(","):
            out.append(f"{rel}: line {n}: {' '.join(f)}: a network line naming replication on a "
                       "managed server: no physical replication reaches it but through the "
                       "provider's reject (v1.3 master spec 6.2)")


def _check_hba(rel, lines, out):
    local = [(n, f) for n, f in lines if f[0] == "local" and len(f) >= 4]
    replication = next(((n, f) for n, f in local if "replication" in f[1].split(",")
                        and {"postgres", "all"} & set(f[2].split(","))), None)
    if replication is None:
        out.append(f"{rel}: no local line allows a replication connection for postgres (local "
                   "replication postgres peer, under the DO NOT TAMPER comment; master spec "
                   "7.3, D164)")
    elif replication[1][3] not in HBA_REPLICATION_METHODS:
        n, f = replication
        out.append(f"{rel}: line {n}: {' '.join(f)}: the hand-over snapshot's pg_basebackup "
                   "connects as postgres over the local socket by peer or trust (master spec "
                   "7.3, D164)")
    for n, f in local:
        databases, users, method = f[1].split(","), f[2].split(","), f[3]
        if databases == ["replication"] or not {"gm_check", "all"} & set(users):
            continue
        if method not in HBA_PASSWORD_METHODS:
            out.append(f"{rel}: line {n}: {' '.join(f)}: comes before any local line admitting "
                       "gm_check by password or trust (local all gm_check scram-sha-256, under "
                       "the DO NOT TAMPER comment; D164, D171)")
            return
        if "all" in databases:
            return
    out.append(f"{rel}: no local line admits gm_check by password or trust (local all gm_check "
               "scram-sha-256, under the DO NOT TAMPER comment; D164, D171)")


def _check_designed_for(data, nodes, out):
    label = "scenario.yaml"
    designed = data.get("designed_for")
    if not isinstance(designed, dict):
        return
    if designed.get("platform") not in (None, "swarm"):
        out.append(f"{label}: designed_for.platform: {designed['platform']} (v0.1: swarm)")
    hosts = {h.get("name"): h for h in designed.get("hosts") or [] if isinstance(h, dict)}
    placement = designed.get("placement") or {}
    if not isinstance(placement, dict):
        return
    for node in nodes:
        name = node.get("name")
        if name not in placement:
            out.append(f"{label}: designed_for.placement: node {name} is not placed")
        elif placement[name] not in hosts:
            out.append(f"{label}: designed_for.placement.{name}: {placement[name]} is not a "
                       "declared host")
    for name in placement:
        if name not in {n.get("name") for n in nodes}:
            out.append(f"{label}: designed_for.placement.{name}: not a node")
    for host_name, host in hosts.items():
        placed = [n for n in nodes if placement.get(n.get("name")) == host_name]
        for key in ("cpu", "memory", "disk"):
            try:
                parse = parse_cpu if key == "cpu" else parse_size
                capacity = parse(host.get(key))
                total = sum(parse(((n.get("resources") or {}).get("reservations") or {})
                                  .get(key)) for n in placed)
            except (ValueError, TypeError):
                continue                 # reported with the resources or the host
            if total > capacity:
                out.append(f"{label}: designed_for.hosts[{host_name}].{key}: the nodes placed "
                           "there reserve more than it has")


# --- v0.4: data files, purposes, domains, governance -----------------------
# (master spec 6.1, 6.7 to 6.9, 11, 14; capture W1 of
# specs/versions/v0.4/wave-log.md, items 0, 1, 5 and 6)

@dataclass
class DataFileCreates:
    """What a data file creates, read line by line (W1 item 0): no SQL
    parser, so a statement inside a DO body or a function is not seen.
    `logins`: the roles created with LOGIN (`CREATE USER` without NOLOGIN,
    `CREATE ROLE` with LOGIN, read up to the statement's `;`) and no
    password of their own (`PASSWORD '...'`), in file order (master spec
    9.7: load-data gives each its secret; a role whose statement sets its
    password keeps it, 16.4: v0.3's scenarios run unchanged)."""
    file: str
    databases: set = field(default_factory=set)
    roles: set = field(default_factory=set)
    pg_cron: bool = False
    logins: list = field(default_factory=list)
    sources: list = field(default_factory=list)   # what was read: the data file, then each
                                                  # domain file (node_creates, v0.5 W2 item 1)


def _statement_login(kind, lines):
    """Whether the role a `CREATE ROLE|USER` statement creates can log in
    with no password of its own; `lines`, the statement's text after the
    name, then the lines after."""
    text = []
    for line in lines:
        line = _SQL_LITERAL_RE.sub("''", line).split("--", 1)[0]
        text.append(line.split(";", 1)[0])
        if ";" in line:
            break
    attributes = " ".join(text)
    if _OWN_PASSWORD_RE.search(attributes):
        return False
    m = None
    for m in _LOGIN_RE.finditer(attributes):
        pass                                 # the last one wins, as in PostgreSQL
    return kind == "user" if m is None else m.group(1) is None


def data_file_creates(text, rel):
    created = DataFileCreates(rel, sources=[rel])
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _CREATE_NAME_RE.match(line)
        if m:
            kind, name = m.group(1).lower(), m.group(2)
            (created.databases if kind == "database" else created.roles).add(name)
            if kind != "database" and name not in created.logins and _statement_login(
                    kind, [line[m.end():], *lines[i + 1:]]):
                created.logins.append(name)
        elif _CREATE_PG_CRON_RE.match(line):
            created.pg_cron = True
    return created


def node_data_file_creates(sdir, node):
    """DataFileCreates of a node's data file (data.file), or None when it
    has none or it does not exist or read."""
    rel = _dict(node.get("data")).get("file")
    path = _inside(sdir, rel) if isinstance(rel, str) else None
    if path is None or not path.is_file():
        return None                          # reported with the node
    try:
        return data_file_creates(path.read_text(encoding="utf-8"), rel)
    except (OSError, UnicodeDecodeError):
        return None


def _data_files(nodes, sdir):
    """node name -> DataFileCreates of its data file (data.file), for each
    node whose data file exists and reads."""
    creates = {}
    for node in nodes:
        created = node_data_file_creates(sdir, node)
        if created is not None:
            creates[node.get("name")] = created
    return creates


def _location_problem(value, by_name, creates):
    """Why `value` is not a location <node>/<database> (W1 item 0): a
    database node, and a database its data file creates; or None."""
    node, sep, database = value.partition("/") if isinstance(value, str) else ("", "", "")
    if not sep or not NAME_RE.match(node) or not SQL_NAME_RE.match(database):
        return f"{value!r} is not a location <node>/<database>"
    if node not in by_name:
        return f"{value}: {node} is not a node"
    role = by_name[node].get("role")
    if role != "database":
        return f"{value}: {node} is not a database node (its role is {role})"
    if by_name[node].get("standby_of") is not None:
        return (f"{value}: {node} is a standby (standby_of {by_name[node]['standby_of']}): a "
                "standby is no location, it holds its primary's copy (v0.5 W2 item 1)")
    created = creates.get(node)
    if created is None:
        return f"{value}: node {node} has no data file to create database {database}"
    if database not in created.databases:
        if created.sources != [created.file]:
            return (f"{value}: {database} is not a database node {node}'s data file or the "
                    f"domains placed on it create ({', '.join(created.sources)})")
        return (f"{value}: {database} is not a database node {node}'s data file "
                f"({created.file}) creates (CREATE DATABASE {database})")
    return None


def check_classification(path, rel, out, domain_databases=None):
    """A classification file (template classification.yaml; v0.4 W1 items 0
    and 6, v0.5 W1 item 7). A scenario's copy keys <database>.<table>.<column>
    (<database>.<schema>.<table>.<column> outside public); a domain's, given
    `domain_databases` (the databases its schema files create or it lists),
    <table>.<column> (<schema>.<table>.<column>), never the database. Returns
    the classes it uses, or None when unusable."""
    content = _load_yaml(path, rel, out, strict=domain_databases is not None)
    if content is None:
        return None
    check_against_schema(content, template_schema("classification.yaml"), rel, out=out)
    placeholders(content, rel, out=out)
    columns = _dict(content).get("columns")
    if not isinstance(columns, dict):
        return None
    used = set()
    for key, cls in columns.items():
        p = f"{rel}: columns.{key}"
        names = key.split(".") if isinstance(key, str) else []
        if domain_databases is None:
            if not (isinstance(key, str) and SCENARIO_CLASSIFICATION_KEY_RE.match(key)):
                out.append(f"{p}: {key!r} is not <database>.<table>.<column> (names "
                           "[a-z_][a-z0-9_]*; <database>.<schema>.<table>.<column> outside "
                           "schema public)")
        elif not (isinstance(key, str) and DOMAIN_CLASSIFICATION_KEY_RE.match(key)):
            out.append(f"{p}: {key!r} is not <table>.<column> (names [a-z_][a-z0-9_]*; "
                       "<schema>.<table>.<column> outside schema public)")
        elif len(names) == 3 and names[0] in domain_databases:
            out.append(f"{p}: keyed with its database {names[0]}: a domain keys "
                       "<table>.<column> (<schema>.<table>.<column> outside public), the "
                       "scenario's copy adds the database (master spec 6.1)")
        elif len(names) == 3 and names[0] == "public":
            out.append(f"{p}: schema public is never written: <table>.<column>")
        if cls not in CLASSES:
            out.append(f"{p}: {cls!r} is not a class ({', '.join(CLASSES)}; "
                       "master spec 11.2)")
        else:
            used.add(cls)
    return used


def _check_fragments(folder, base, scripts_allowed, out, scheduler=True, api=False,
                     partner=False, public=False):
    """A folder of fragments (formats, "Purpose folder" and "Domain
    folder"): queries.yaml, schedule.yaml and jobs.yaml with the scenario
    file's top-level keys holding only what they add, and builders/ or
    scripts/ folders; with `api`, an api node's api.yaml fragment, routes/
    and db/ (W1 items 5 and 7); without `scheduler`, those only; with
    `partner`, a partner folder's one data.sql, its state in the partners'
    database (v0.5 W2 item 1); with `public`, a public/<name>/ folder, whose
    data.sql is refused: a partner's state lives in partners/<prefix>/ (spec
    D369). A queries fragment is checked as a node's repository."""
    rel = _rel(folder, base)
    files, folders = (), ()
    if scheduler:
        files += FRAGMENT_FILES
        folders += FRAGMENT_FOLDERS if scripts_allowed else FRAGMENT_FOLDERS[:1]
    if api:
        files += API_FRAGMENT_FILES
        folders += API_FRAGMENT_FOLDERS
    if partner:
        files += (PARTNER_DATA_FILE,)
    loaded = {}
    for entry in sorted(folder.iterdir()):
        shown = f"{rel}/{entry.name}"
        if entry.is_dir() and entry.name in folders:
            continue
        if partner and entry.is_file() and entry.name == PARTNER_DATA_FILE:
            continue                         # read by the domain's SECURITY DEFINER check
        if public and entry.name == PARTNER_DATA_FILE:
            out.append(f"{shown}: a public endpoint's folder plants no state: a partner's "
                       f"{PARTNER_DATA_FILE} lives in producers/partners/<prefix>/ (spec D369)")
            continue
        if not (entry.is_file() and entry.name in files):
            out.append(f"{shown}{'/' if entry.is_dir() else ''}: not a fragment ("
                       f"{', '.join(files + tuple(f + '/' for f in folders))})")
            continue
        loaded[entry.name] = _load_yaml(entry, shown, out, strict=True)
    allowed = {"queries.yaml": ("queries",), "jobs.yaml": ("jobs",),
               "schedule.yaml": SCHEDULE_FRAGMENT_KEYS, "api.yaml": API_YAML_KEYS}
    for fname, content in loaded.items():
        shown = f"{rel}/{fname}"
        if content is None:
            continue
        if not isinstance(content, dict):
            out.append(f"{shown}: top level: not a mapping")
            continue
        for key in content:
            if key not in allowed[fname]:
                why = "; intensity and timeline are the scenario's" \
                    if fname == "schedule.yaml" else ""
                out.append(f"{shown}: {key}: not a key of a {fname} fragment "
                           f"({', '.join(allowed[fname])}){why}")
    if loaded.get("queries.yaml") is not None:
        seeds = [(f"{rel}/{name}", folder / name) if (folder / name).is_dir() else None
                 for name in FRAGMENT_FOLDERS]
        _check_queries(f"{rel}/queries.yaml", loaded["queries.yaml"], seeds[0], out,
                       seeds[1] if scripts_allowed else None)
    if isinstance(loaded.get("api.yaml"), dict):
        _check_api_fragment(f"{rel}/api.yaml", loaded["api.yaml"], out)


def _check_api_fragment(rel, content, out):
    """An api.yaml fragment's keys (W1 item 5): endpoints.<name> with hosts and
    optionally credentials, connections.<name> in schedule.yaml's two forms.
    Its two files per endpoint and its hosts against the topology are the
    scenario's checks."""
    endpoints = content.get("endpoints", {})
    if not isinstance(endpoints, dict):
        out.append(f"{rel}: endpoints: not a mapping of endpoint name -> its hosts")
        endpoints = {}
    for name, entry in endpoints.items():
        p = f"{rel}: endpoints.{name}"
        if not (isinstance(name, str) and ENDPOINT_RE.match(name)):
            out.append(f"{p}: {name!r} is not an endpoint name ([a-z][a-z0-9_]*, a Python "
                       "module's)")
        if not isinstance(entry, dict):
            out.append(f"{p}: not a mapping (hosts, credentials)")
            continue
        _unknown_keys(entry, ENDPOINT_KEYS, p, "an endpoint", out)
        hosts = entry.get("hosts")
        if not (isinstance(hosts, list) and hosts and all(isinstance(h, str) for h in hosts)):
            out.append(f"{p}.hosts: not a non-empty list of hostnames")
        creds = entry.get("credentials")
        if "credentials" in entry and not (
                isinstance(creds, list) and creds
                and all(isinstance(c, str) and SCRIPT_CONNECTION_RE.match(c) for c in creds)):
            out.append(f"{p}.credentials: not a non-empty list of credential names "
                       "([a-z][a-z0-9_]*); absent for a public endpoint")
    connections = content.get("connections", {})
    if not isinstance(connections, dict):
        out.append(f"{rel}: connections: not a mapping of connection name -> connection")
        connections = {}
    for name, conn in connections.items():
        p = f"{rel}: connections.{name}"
        if not isinstance(conn, dict):
            out.append(f"{p}: not a mapping")
            continue
        _unknown_keys(conn, CONNECTION_KEYS + HTTP_CONNECTION_KEYS, p, "a connection", out)


def _domain_schema_files(domain_dir, data):
    """(database or None, path) of each schema file of a domain."""
    databases = data.get("databases")
    if isinstance(databases, list):
        return [(db, domain_dir / "data" / db / "schema.sql") for db in databases
                if isinstance(db, str) and SQL_NAME_RE.match(db)]
    rel = data.get("schema")
    path = _inside(domain_dir, rel) if isinstance(rel, str) else None
    return [(None, path)] if path is not None else []


def _domain_tables(files, label, out):
    """The tables of a domain's schema files, keyed as its classification keys
    them (<table>, <schema>.<table> outside public), partitions aside: a
    partition goes with its parent. Returns (tables, databases created)."""
    tables, databases = {}, set()
    for db, path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        databases |= data_file_creates(text, str(path)).databases
        if db is not None:
            databases.add(db)
        for m in _CREATE_TABLE_RE.finditer(text):
            if _PARTITION_OF_RE.match(m.group(2)):
                continue
            name = m.group(1).lower()
            name = name[len("public."):] if name.startswith("public.") else name
            if name in tables and tables[name] != db:
                out.append(f"{label}: table {name} in databases {tables[name]} and {db}: a "
                           "part keeps its keys unique across its databases (formats.md "
                           "\"Domain\")")
            tables.setdefault(name, db)
    return set(tables), databases


def _sibling_domain(domain_dir, did):
    """The domain.yaml of a domain beside this one, or None."""
    path = domain_dir.parent / did / "domain.yaml"
    if not (isinstance(did, str) and PURPOSE_ID_RE.match(did) and path.is_file()):
        return None
    try:
        data = strict_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else {}


def _check_domain_part(domain_dir, data, label, out):
    """A part's keys (formats.md "domain.yaml must contain"; W1 item 7): one
    core, beside it, itself no part; lands_with its core; databases; derive."""
    did = domain_dir.name
    requires = data.get("requires")
    if "requires" not in data:
        for key in DOMAIN_PART_KEYS:
            if key in data:
                out.append(f"{label}: {key}: a part's key, but {did} requires no core "
                           "(requires: [<core>])")
        return
    if not (isinstance(requires, list) and len(requires) == 1
            and isinstance(requires[0], str) and PURPOSE_ID_RE.match(requires[0])):
        out.append(f"{label}: requires: {requires!r} is not one core's domain id, "
                   "[<core>] (one level only)")
        return
    core = requires[0]
    core_data = _sibling_domain(domain_dir, core) if core != did else None
    if core == did:
        out.append(f"{label}: requires: {did} cannot require itself")
    elif core_data is None:
        out.append(f"{label}: requires: {core}: no domain {core} beside it "
                   f"({_rel(domain_dir.parent / core / 'domain.yaml', domain_dir.parent.parent)}): "
                   "a part is taken only with its core")
    elif "requires" in core_data:
        out.append(f"{label}: requires: {core} is itself a part (requires "
                   f"{core_data['requires']}): a part requires a core, one level only")
    if "lands_with" in data and data["lands_with"] != core:
        out.append(f"{label}: lands_with: {data['lands_with']!r} is not its core {core}")
    databases = data.get("databases")
    if "databases" in data:
        if not (isinstance(databases, list) and databases
                and all(isinstance(d, str) and SQL_NAME_RE.match(d) for d in databases)
                and len(set(databases)) == len(databases)):
            out.append(f"{label}: databases: {databases!r} is not a list of unique database "
                       "names ([a-z_][a-z0-9_]*)")
        for key in ("schema", "load"):
            if key in data:
                out.append(f"{label}: {key}: absent with databases (data/<database>/"
                           f"{key}.sql for each)")
        for db in databases if isinstance(databases, list) else []:
            for fname in ("schema.sql", "load.sql"):
                if isinstance(db, str) and SQL_NAME_RE.match(db) \
                        and not (domain_dir / "data" / db / fname).is_file():
                    out.append(f"{_rel(domain_dir / 'data' / db / fname, domain_dir.parent.parent)}: "
                               f"missing file ({label} databases: {db})")
    derive = data.get("derive")
    if "derive" in data:
        after = derive.get("after") if isinstance(derive, dict) else None
        if not (isinstance(derive, dict) and set(derive) == {"after"}
                and isinstance(after, list) and after):
            out.append(f"{label}: derive: {derive!r} is not {{after: [<domain>, ...]}}")
        for item in after if isinstance(after, list) else []:
            if item == did or _sibling_domain(domain_dir, item) is None:
                out.append(f"{label}: derive.after: {item!r} is not another domain of the "
                           "catalogue")
        if not (domain_dir / "data" / "derive.sql").is_file():
            out.append(f"{_rel(domain_dir / 'data' / 'derive.sql', domain_dir.parent.parent)}: "
                       f"missing file ({label} derive)")


def _check_register(path, rel, tables, out):
    """The register fragment (template register.yaml; D334): every table of
    the domain in exactly one processing activity."""
    content = _load_yaml(path, rel, out, strict=True)
    if content is None:
        return
    check_against_schema(content, template_schema("register.yaml"), rel, out=out)
    placeholders(content, rel, out=out)
    activities = _dict(content).get("activities")
    if not isinstance(activities, list):
        return
    seen, held = set(), {}
    for i, act in enumerate(activities):
        if not isinstance(act, dict):
            continue                         # reported against the template
        aid = act.get("id")
        p = f"{rel}: activities[{aid if isinstance(aid, str) else i}]"
        if not (isinstance(aid, str) and PURPOSE_ID_RE.match(aid)):
            out.append(f"{p}.id: {aid!r} is not an activity id ([a-z][a-z0-9-]*)")
        elif aid in seen:
            out.append(f"{p}.id: {aid} twice")
        seen.add(aid)
        retention = act.get("retention")
        then = retention.get("then") if isinstance(retention, dict) else None
        if isinstance(retention, dict) and "then" in retention and then not in RETENTION_ENDS:
            out.append(f"{p}.retention.then: {then!r} is not {' or '.join(RETENTION_ENDS)}")
        listed = act.get("tables")
        for table in listed if isinstance(listed, list) else []:
            if not (isinstance(table, str) and DOMAIN_TABLE_RE.match(table)) \
                    or table not in tables:
                out.append(f"{p}.tables: {table!r} is not a table of the domain's schema "
                           "(<table>, <schema>.<table> outside public)")
                continue
            held.setdefault(table, []).append(str(aid))
    for table in sorted(tables):
        owners = held.get(table, [])
        if not owners:
            out.append(f"{rel}: activities: table {table} is in no activity (every table "
                       "belongs to exactly one, D334)")
        elif len(owners) > 1:
            out.append(f"{rel}: activities: table {table} is in {len(owners)} activities "
                       f"({', '.join(owners)}); every table belongs to exactly one (D334)")


def _check_producers(folder, base, out):
    """A domain's producers/ (or a variant's profile, laid out alike; formats.md
    "Producer material", D344, W1 item 7): producers/<node>/ for a scheduler
    node, api/<node>/ for an api node, partners/<partner>/ and public/<name>/
    for a partner's back end and endpoints; nothing at its root."""
    rel = _rel(folder, base)
    for entry in sorted(folder.iterdir()):
        shown = f"{rel}/{entry.name}"
        if not entry.is_dir():
            out.append(f"{shown}: a fragment at producers/' root: fragments sit in "
                       "producers/<node>/, one folder per node they target (D344)")
            continue
        if entry.name not in RESERVED_PRODUCER_FOLDERS:
            if not NAME_RE.match(entry.name):
                out.append(f"{shown}/: {entry.name} is not a node name")
            else:
                _check_fragments(entry, base, True, out)
            continue
        for sub in sorted(entry.iterdir()):
            sub_shown = f"{shown}/{sub.name}"
            if not sub.is_dir():
                what = "api node" if entry.name == "api" else "partner"
                out.append(f"{sub_shown}: not a folder: {entry.name}/ holds one folder per "
                           f"{what}")
            elif not NAME_RE.match(sub.name):
                out.append(f"{sub_shown}/: {sub.name} is not a "
                           f"{'node' if entry.name == 'api' else 'partner'} name")
            elif entry.name == "api":
                _check_fragments(sub, base, True, out, scheduler=False, api=True)
            else:
                if entry.name == "partners" and not PARTNER_PREFIX_RE.match(sub.name):
                    out.append(f"{sub_shown}/: {sub.name} is not a partner's prefix "
                               "([a-z][a-z0-9]{0,15}: its role, schema, keys' and endpoints' "
                               "prefix; v0.5 W2 item 0)")
                _check_fragments(sub, base, True, out, api=True,
                                 partner=entry.name == "partners",
                                 public=entry.name == "public")


def _check_scale(scale, p, out):
    if not isinstance(scale, dict):
        return                               # reported against the template
    for axis in SCALE_AXES:
        values = scale.get(axis)
        if axis in scale and not (
                isinstance(values, dict) and values
                and all(isinstance(k, str) for k in values)
                and all(isinstance(v, (int, float, str)) and not isinstance(v, bool)
                        for v in values.values())):
            out.append(f"{p}.{axis}: not a non-empty map of name -> number or text")
    for axis in scale:
        if axis not in SCALE_AXES:
            out.append(f"{p}.{axis}: not a scale axis ({', '.join(SCALE_AXES)})")


def _check_tags(tags, p, out):
    if not isinstance(tags, list):
        if tags is not None:
            out.append(f"{p}: not a list of tags")
        return
    for tag in tags:
        if tag not in TAGS_MATURITY + TAGS_REACH + TAGS_TRAITS:
            out.append(f"{p}: {tag!r} is not a tag of the vocabulary (maturity "
                       f"{', '.join(TAGS_MATURITY)}; reach {', '.join(TAGS_REACH)}; traits "
                       f"{', '.join(TAGS_TRAITS)}; D263)")
    for axis, vocab in (("maturity", TAGS_MATURITY), ("reach", TAGS_REACH)):
        taken = [t for t in tags if t in vocab]
        if len(taken) > 1:
            out.append(f"{p}: {len(taken)} {axis} tags ({', '.join(taken)}): a setup has at "
                       "most one")


def _check_variants(domain_dir, data, base, label, out):
    """variants/ (formats.md "Variants, scale and tags", D263, D301; W1 item
    7): at least one manifest; a core's names its parts, sets the three axes,
    takes its tags from the vocabulary and lists purposes that fit; a part's,
    named after its core's variant, holds scale and purposes only."""
    vdir = domain_dir / "variants"
    vrel = _rel(vdir, base)
    if not vdir.is_dir():
        out.append(f"{vrel}/: missing folder (a domain has at least one variant, "
                   "variants/<variant>.yaml)")
        return
    did = domain_dir.name
    requires = data.get("requires")
    core = requires[0] if isinstance(requires, list) and len(requires) == 1 else None
    is_part = "requires" in data
    fits = data.get("purposes") if isinstance(data.get("purposes"), list) else []
    manifests = sorted(p for p in vdir.iterdir() if p.is_file() and p.suffix == ".yaml")
    if not manifests:
        out.append(f"{vrel}/: no variant (a domain has at least one, variants/<variant>.yaml)")
    names = {p.stem for p in manifests}
    for entry in sorted(vdir.iterdir()):
        shown = f"{vrel}/{entry.name}"
        if entry.is_file() and entry.suffix == ".yaml":
            continue
        if not entry.is_dir():
            out.append(f"{shown}: not a variant (<variant>.yaml, <variant>/producers/)")
        elif entry.name not in names:
            out.append(f"{shown}/: no manifest {entry.name}.yaml beside it")
        else:
            for sub in sorted(entry.iterdir()):
                if sub.name != "producers" or not sub.is_dir():
                    out.append(f"{shown}/{sub.name}: not a variant's profile (producers/)")
                else:
                    _check_producers(sub, base, out)
    for path in manifests:
        rel = _rel(path, base)
        variant = path.stem
        if not NAME_RE.match(variant):
            out.append(f"{rel}: {variant} is not a variant name ([a-z][a-z0-9-]*)")
        content = _load_yaml(path, rel, out, strict=True)
        if content is None:
            continue
        check_against_schema(content, template_schema("variant.yaml"), rel, out=out)
        placeholders(content, rel, out=out)
        if not isinstance(content, dict):
            continue
        _check_scale(content.get("scale"), f"{rel}: scale", out)
        purposes = content.get("purposes")
        for pid in purposes if isinstance(purposes, list) else []:
            if pid not in fits:
                out.append(f"{rel}: purposes: {pid!r} is not among {label}'s purposes")
        if is_part:
            for key in content:
                if key not in ("scale", "purposes"):
                    out.append(f"{rel}: {key}: a part's manifest holds scale and purposes "
                               "only (D301)")
            core_manifest = domain_dir.parent / str(core) / "variants" / f"{variant}.yaml"
            core_variant = _sibling_yaml(core_manifest) if core else None
            if core and core_variant is None:
                out.append(f"{rel}: no variant {variant} of its core {core} "
                           f"({_rel(core_manifest, base)}): a part's manifest takes its "
                           "core variant's name (D301)")
            elif core and did not in (core_variant.get("parts") or []):
                out.append(f"{rel}: {core}'s variant {variant} does not name {did} in its "
                           "parts (D301)")
            continue
        for key in ("parts", "tags"):
            if key not in content:
                out.append(f"{rel}: {key}: missing (a core's variant)")
        _check_tags(content.get("tags"), f"{rel}: tags", out)
        parts = content.get("parts")
        if "parts" in content and not isinstance(parts, list):
            out.append(f"{rel}: parts: not a list of domain ids")
        for part in parts if isinstance(parts, list) else []:
            part_data = _sibling_domain(domain_dir, part)
            if part_data is None:
                out.append(f"{rel}: parts: {part!r} is not a domain of the catalogue")
            elif part_data.get("requires") != [did]:
                out.append(f"{rel}: parts: {part} does not require {did}")
            elif not (domain_dir.parent / part / "variants" / f"{variant}.yaml").is_file():
                out.append(f"{rel}: parts: {part} has no manifest variants/{variant}.yaml "
                           "(its own axes, D301)")


def _sibling_yaml(path):
    """A YAML mapping read for a cross-reference, or None when absent or unusable."""
    if not path.is_file():
        return None
    try:
        data = strict_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def check_domain_dir(domain_dir, label_base=None):
    """Missing items of a domain folder (format skill, "Domain"; formats.md
    "Domain"; v0.5 master spec 6.1, 8.2 to 8.6; v0.5 W1 item 7)."""
    domain_dir = Path(domain_dir)
    base = Path(label_base) if label_base else domain_dir.parent.parent
    label = _rel(domain_dir / "domain.yaml", base)
    out = []
    data = _load_yaml(domain_dir / "domain.yaml", label, out, strict=True)
    if data is None:
        return out
    check_against_schema(data, template_schema("domain.yaml"), label, out=out)
    placeholders(data, label, out=out)
    if not isinstance(data, dict):
        return out
    if data.get("id") != domain_dir.name:
        out.append(f"{label}: id: {data.get('id')} is not the folder name {domain_dir.name}")
    if "engines" in data:
        problem = engine_range_problem(data["engines"])
        if problem:
            out.append(f"{label}: engines: {problem}")
    if not PURPOSE_ID_RE.match(domain_dir.name):
        out.append(f"{label}: id: {domain_dir.name} is not a domain id ([a-z][a-z0-9-]*)")
    elif domain_dir.name == PARTNERS_DATABASE:
        out.append(f"{label}: id: {PARTNERS_DATABASE} is reserved: it names the partners' "
                   "database (a coherence check's reads), never a domain (W2 item 0)")
    if "databases" not in data:
        for key in ("schema", "load"):
            if key not in data:
                out.append(f"{label}: {key}: missing (required without databases)")
    if ("policy" in data) != ("governance" in data):
        have, lack = ("policy", "governance") if "policy" in data else ("governance", "policy")
        out.append(f"{label}: {have}: without {lack}: a domain's default policy comes with "
                   "its governance fragment, both or neither")
    _check_domain_part(domain_dir, data, label, out)
    tables, databases = _domain_tables(_domain_schema_files(domain_dir, data), label, out)
    for key in ("schema", "load", "classification", "register", "notes", "policy",
                "governance"):
        rel = data.get(key)
        if not isinstance(rel, str):
            continue                         # reported against the template
        path = _inside(domain_dir, rel)
        if path is None or not path.is_file():
            out.append(f"{_rel(domain_dir / rel, base)}: missing file ({label} {key})")
        elif key == "classification":
            check_classification(path, _rel(path, base), out, domain_databases=databases)
        elif key == "register":
            _check_register(path, _rel(path, base), tables, out)
        elif key == "governance":
            content = _load_yaml(path, _rel(path, base), out, strict=True)
            if content is not None and not isinstance(content, dict):
                out.append(f"{_rel(path, base)}: top level: not a mapping (a governance: "
                           "fragment)")
    producers = data.get("producers")
    if isinstance(producers, str):
        path = _inside(domain_dir, producers)
        if path is None or not path.is_dir():
            out.append(f"{_rel(domain_dir / producers, base)}/: missing folder "
                       f"({label} producers)")
        else:
            _check_producers(path, base, out)
    _check_variants(domain_dir, data, base, label, out)
    _check_domain_module_material(domain_dir, data, base, label, out)
    for path in _domain_sql_files(domain_dir, data):
        _check_security_definer(path, _rel(path, base), out)
    _check_part_sql(domain_dir, data, base, out)
    check_domain_overview(domain_dir, data, base, label, out)
    purposes = data.get("purposes")
    for pid in purposes if isinstance(purposes, list) else []:
        if not (isinstance(pid, str) and PURPOSE_ID_RE.match(pid)):
            out.append(f"{label}: purposes: {pid!r} is not a purpose id ([a-z][a-z0-9-]*)")
    return out


def check_purpose_dir(purpose_dir, label_base=None, catalog_root=None):
    """Missing items of a purpose folder (format skill, "Purpose folder";
    master spec 6.7, 8; W1 item 5). Its domains are looked up under
    `catalog_root`, by default the folder holding purposes/."""
    purpose_dir = Path(purpose_dir)
    base = Path(label_base) if label_base else purpose_dir.parent.parent
    catalog_root = Path(catalog_root) if catalog_root else purpose_dir.parent.parent
    label = _rel(purpose_dir / "purpose.yaml", base)
    out = []
    data = _load_yaml(purpose_dir / "purpose.yaml", label, out)
    if data is None:
        return out
    check_against_schema(data, template_schema("purpose.yaml"), label, out=out)
    placeholders(data, label, out=out)
    if not isinstance(data, dict):
        return out
    pid = purpose_dir.name
    if data.get("id") != pid:
        out.append(f"{label}: id: {data.get('id')} is not the folder name {pid}")
    if not PURPOSE_ID_RE.match(pid):
        out.append(f"{label}: id: {pid} is not a purpose id ([a-z][a-z0-9-]*)")
    if not (purpose_dir / "gm.md").is_file():
        out.append(f"{_rel(purpose_dir / 'gm.md', base)}: missing file")
    domains = data.get("domains")
    for did in domains if isinstance(domains, list) else []:
        domain_file = catalog_root / "domains" / str(did) / "domain.yaml"
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            out.append(f"{label}: domains: {did!r} is not a domain id ([a-z][a-z0-9-]*)")
        elif not domain_file.is_file():
            out.append(f"{label}: domains: {did} is not a domain (no domains/{did}/domain.yaml "
                       "in the catalog)")
        else:
            try:
                listed = _dict(yaml.safe_load(domain_file.read_text(encoding="utf-8")))
            except (yaml.YAMLError, UnicodeDecodeError):
                continue                     # reported with the domain
            if pid not in (listed.get("purposes") or []):
                out.append(f"{label}: domains: domain {did} does not list {pid} in its "
                           "domain.yaml purposes")
    if "kind" in data and data["kind"] not in PURPOSE_KINDS:
        out.append(f"{label}: kind: {data['kind']} is not one of {', '.join(PURPOSE_KINDS)} "
                   "(master spec 8.2)")
    parts = _dict(data.get("parts"))
    for part in parts:
        if base_part(part) is None:
            out.append(f"{label}: parts.{part}: not a part ({_parts_text()}; <w> "
                       "[a-z][a-z0-9]*)")
    databases = [p for p in parts if is_database_part(p)]
    runners = [p for p in parts if is_runner_part(p)]
    ddl_parts = _dict(data.get("ddl"))
    jobs = [j for j in data.get("jobs") or [] if isinstance(j, dict)] \
        if isinstance(data.get("jobs"), list) else []
    names = []
    for i, job in enumerate(jobs):
        p = f"{label}: jobs[{_item_label(job, i)}]"
        if job.get("name") in names:
            out.append(f"{p}: duplicate job name")
        names.append(job.get("name"))
        _check_job_part(job, p, runners, databases, ddl_parts, out)
        for key in DATABASE_PARTS:
            if key in job and job[key] not in databases:
                out.append(f"{p}.{key}: {job[key]} is not a declared database part "
                           f"({', '.join(databases)})")
        if "method" in job and job["method"] not in JOB_METHODS:
            out.append(f"{p}.method: {job['method']} is not one of {', '.join(JOB_METHODS)} "
                       "(master spec 8.6)")
        if "cadence" in job:
            problem = _cron_problem(job["cadence"])
            if problem:
                out.append(f"{p}.cadence: {problem}")
    trace = data.get("trace")
    for i, item in enumerate(trace if isinstance(trace, list) else []):
        if not isinstance(item, dict):
            continue
        p = f"{label}: trace[{i}]"
        if "kind" in item and item["kind"] not in TRACE_KINDS:
            out.append(f"{p}.kind: {item['kind']} is not one of {', '.join(TRACE_KINDS)} "
                       "(master spec 8.3)")
        if "part" in item and item["part"] not in parts:
            out.append(f"{p}.part: {item['part']} is not a declared part")
        if ("table" in item) == ("file" in item):
            out.append(f"{p}: exactly one of table and file (it has "
                       f"{'both' if 'table' in item else 'neither'})")
        if "run_column" in item and "table" not in item:
            out.append(f"{p}.run_column: only with table")
        if "file" in item:
            problem = _path_problem(item["file"])
            if problem:
                out.append(f"{p}.file: {problem}")
    invariants = data.get("invariants")
    ids = []
    for i, inv in enumerate(invariants if isinstance(invariants, list) else []):
        if not isinstance(inv, dict):
            continue
        iid = inv.get("id")
        p = f"{label}: invariants[{_item_label(inv, i)}]"
        if "id" in inv and not (isinstance(iid, str) and INVARIANT_ID_RE.match(iid)):
            out.append(f"{p}.id: {iid!r} is not [A-Z]{{1,2}}[0-9]+, one or two capitals then "
                       "digits (LO1, R1)")
        elif iid in ids:
            out.append(f"{p}: duplicate invariant id")
        ids.append(iid)
        check = inv.get("check")
        if isinstance(check, str):
            path = _inside(purpose_dir, check)
            if path is None or not path.is_file() or not check.startswith("checks/"):
                out.append(f"{_rel(purpose_dir / check, base)}: missing file "
                           f"(invariants[{_item_label(inv, i)}].check, a file of checks/)")
    moved = data.get("data_moved")
    moved_jobs = []
    for i, entry in enumerate(moved if isinstance(moved, list) else []):
        if not isinstance(entry, dict):
            continue
        job = entry.get("job")
        p = f"{label}: data_moved[{job if isinstance(job, str) else i}]"
        if "job" in entry and job not in names:
            out.append(f"{p}.job: {job} is not a job of the purpose")
        elif job in moved_jobs:
            out.append(f"{p}: more than one entry for job {job}")
        moved_jobs.append(job)
        reads = entry.get("reads")
        for key in reads if isinstance(reads, list) else []:
            if not (isinstance(key, str) and SCENARIO_CLASSIFICATION_KEY_RE.match(key)):
                out.append(f"{p}.reads: {key!r} is not a classification key "
                           "<database>.<table>.<column> (<database>.<schema>.<table>.<column> "
                           "outside public: clinic.ops.notifications.payload)")
        writes = entry.get("writes")
        for item in writes if isinstance(writes, list) else []:
            m = PART_TABLE_RE.match(item) if isinstance(item, str) else None
            if m is None:
                out.append(f"{p}.writes: {item!r} is not <part>:<table>")
            elif m.group(1) not in parts:
                out.append(f"{p}.writes: {item}: {m.group(1)} is not a declared part")
    if jobs and all(j.get("method") == PG_CRON_METHOD for j in jobs):
        for part in runners:
            out.append(f"{label}: parts.{part}: every job of the purpose is a {PG_CRON_METHOD} "
                       "job, run in a database part, so it declares no runner (capture W4 "
                       "item 0)")
    for name in names:
        if isinstance(moved, list) and name not in moved_jobs:
            out.append(f"{label}: data_moved: no entry for job {name} (one entry per job)")
    roles = data.get("roles")
    for i, role in enumerate(roles if isinstance(roles, list) else []):
        if isinstance(role, dict) and "part" in role and role["part"] not in databases:
            out.append(f"{label}: roles[{_item_label(role, i)}].part: {role['part']} is not a "
                       f"declared database part ({', '.join(databases)})")
    _check_purpose_v05(purpose_dir, data, label, base, parts, jobs, out)
    _check_purpose_module_material(purpose_dir, data, parts, base, label, out)
    return out


def _check_job_part(job, p, runners, databases, ddl_parts, out):
    """A job's `part` (capture W4 item 0): a declared runner (`runner`,
    `runner_<w>`) for every job but a pg_cron one, which names the declared
    database part it runs in, that part's `ddl:` scheduling it."""
    if "part" not in job:
        return                               # reported against the template
    part, method = job["part"], job.get("method")
    if method == PG_CRON_METHOD:
        if part not in databases:
            out.append(f"{p}.part: {part} is not a declared database part "
                       f"({', '.join(databases) or 'none'}): a {PG_CRON_METHOD} job names the "
                       "database part it runs in, never a runner (capture W4 item 0)")
        elif part not in ddl_parts:
            out.append(f"{p}.part: {part}: a {PG_CRON_METHOD} job is scheduled by its part's "
                       f"ddl:, and the purpose has no ddl.{part} (capture W4 item 0)")
    elif part not in runners:
        out.append(f"{p}.part: {part} is not a declared runner part "
                   f"({', '.join(runners) or 'none'}; a runner part is runner or runner_<w>)"
                   + (f"; only a {PG_CRON_METHOD} job runs in a database part"
                      if is_database_part(part) else ""))


def _find_catalog_unit(kind, uid, catalog_root):
    """(data or None, problem or None, missing items) of a purpose or domain,
    looked up in the catalog only (W1 item 0)."""
    folder = "purposes" if kind == "purpose" else "domains"
    if not (isinstance(uid, str) and PURPOSE_ID_RE.match(uid)):
        return None, f"{uid!r} is not a {kind} id ([a-z][a-z0-9-]*)", []
    directory = Path(catalog_root) / folder / uid
    if not (directory / f"{kind}.yaml").is_file():
        return None, f"{kind} {uid} not found (looked in {folder}/{uid}/ of the catalog)", []
    if kind == "purpose":
        missing = check_purpose_dir(directory, Path(catalog_root), catalog_root)
    else:
        missing = check_domain_dir(directory, Path(catalog_root))
    if any("cannot be read" in m for m in missing):
        return None, None, missing
    data = yaml.safe_load((directory / f"{kind}.yaml").read_text(encoding="utf-8"))
    return (data if isinstance(data, dict) else None), None, missing


def _check_domain(data, catalog_root, out):
    """domain: names a domain of the catalog, which loads (master spec 6.1)."""
    if "domain" not in data or data["domain"] is None:
        return
    _, problem, missing = _find_catalog_unit("domain", data["domain"], catalog_root)
    out.extend(m for m in missing if m not in out)
    if problem:
        out.append(f"scenario.yaml: domain: {problem}")


AT_RE = re.compile(r"^([a-z]([a-z0-9-]{0,61}[a-z0-9])?)/([a-z_][a-z0-9_]*)$")
DOMAINS_ENTRY_KEYS = ("id", "variant", "at")


def _at_problem(value, by_name):
    """Why an at: value is not a database node's node/database, or None. Whether
    the scenario's data creates the database is the coherence check's (W2)."""
    m = AT_RE.match(value) if isinstance(value, str) else None
    if m is None:
        return f"{value!r} is not <node>/<database>"
    node = by_name.get(m.group(1))
    if node is None:
        return f"{value}: {m.group(1)} is not a node of the topology"
    if node.get("role") != "database":
        return f"{value}: {m.group(1)} is not a database node (role {node.get('role')})"
    return None


def check_domains_entries(data, catalog_root=REPO_ROOT, label="scenario.yaml"):
    """(domains by id, problems) of scenario.yaml's domains: (formats.md
    "Composing domains"; v0.5 master spec 6.2, 8.5; W1 items 2 and 7): each id
    a domain of the catalog, once; a part only with its core, no variant of its
    own, among its core variant's parts, beside its core when it lands_with
    it; a core's variant one of its manifests; at: a database node's
    node/database, a map of them for a part with databases. Each domain's
    own missing items are listed too. `domains` maps id -> (entry, domain.yaml)."""
    out = []
    nodes = [n for n in data.get("nodes") or [] if isinstance(n, dict)]
    by_name = {n.get("name"): n for n in nodes}
    domains = data.get("domains")
    if "domain" in data and data.get("domain") is not None:
        out.append(f"{label}: domain: and domains: both: a scenario lists domain: (one "
                   "domain) or domains:, never both")
    if not (isinstance(domains, list) and domains):
        out.append(f"{label}: domains: not a non-empty list of domains")
        return {}, out
    found = {}
    for i, entry in enumerate(domains):
        did = entry.get("id") if isinstance(entry, dict) else None
        p = f"{label}: domains[{did if isinstance(did, str) else i}]"
        if not isinstance(entry, dict):
            out.append(f"{p}: not a mapping (id, variant, at)")
            continue
        _unknown_keys(entry, DOMAINS_ENTRY_KEYS, p, "a domains: entry", out)
        for key in ("id", "at"):
            if key not in entry:
                out.append(f"{p}.{key}: missing")
        if did in found:
            out.append(f"{p}.id: {did} listed twice")
            continue
        if "id" not in entry:
            continue
        ddata, problem, missing = _find_catalog_unit("domain", did, catalog_root)
        out.extend(m for m in missing if m not in out)
        if problem:
            out.append(f"{p}.id: {problem}")
        elif ddata is not None:
            found[did] = (entry, ddata)
    for did, (entry, ddata) in found.items():
        p = f"{label}: domains[{did}]"
        requires = ddata.get("requires")
        core = requires[0] if isinstance(requires, list) and requires else None
        if "requires" in ddata:
            if "variant" in entry:
                out.append(f"{p}.variant: on a part: the variant is its core's entry's")
            if core not in found:
                out.append(f"{p}: part {did} without its core {core}: a part is taken only "
                           f"with its core (domains: lists {core} beside it)")
            else:
                core_entry = found[core][0]
                variant = core_entry.get("variant")
                manifest = _sibling_yaml(Path(catalog_root) / "domains" / str(core)
                                         / "variants" / f"{variant}.yaml")
                parts = manifest.get("parts") if manifest else None
                if variant is not None and isinstance(parts, list) and did not in parts:
                    out.append(f"{p}: not a part of {core}'s variant {variant} (its parts: "
                               f"{', '.join(map(str, parts)) or 'none'})")
                if "lands_with" in ddata and entry.get("at") != core_entry.get("at"):
                    out.append(f"{p}.at: {entry.get('at')}: {did} lands_with {core}, whose "
                               f"at: is {core_entry.get('at')}")
        else:
            variant = entry.get("variant")
            if "variant" not in entry:
                out.append(f"{p}.variant: missing (required on a core's entry)")
            elif not (Path(catalog_root) / "domains" / did / "variants"
                      / f"{variant}.yaml").is_file():
                out.append(f"{p}.variant: {variant!r} is not a variant of {did} "
                           f"(domains/{did}/variants/<variant>.yaml)")
        at = entry.get("at")
        databases = ddata.get("databases")
        if "at" not in entry:
            continue
        if isinstance(databases, list):
            if not (isinstance(at, dict) and set(at) == set(databases)):
                out.append(f"{p}.at: {at!r} is not a map from each of {did}'s databases "
                           f"({', '.join(map(str, databases))}) to <node>/<database>")
            for db, value in at.items() if isinstance(at, dict) else ():
                problem = _at_problem(value, by_name)
                if problem:
                    out.append(f"{p}.at.{db}: {problem}")
        else:
            problem = _at_problem(at, by_name)
            if problem:
                out.append(f"{p}.at: {problem}")
    return found, out


def check_composition(data, sdir, catalog_root=REPO_ROOT):
    """Problems of a scenario's domains: and its composition record (formats.md
    "Composing domains"; v0.5 master spec 8.5, 15; W1 item 7): composition.yaml
    required with domains:, refused without; its domains equal to
    scenario.yaml's (id, variant, at), lands_with exactly for a domain
    declaring it; order every id once, a part after its core, a derivation's
    domain after its after; derive only for a domain declaring it, its after
    the declared one; keys by listed parts; scale {checked, note}; left_out
    (v0.5 chunk 29's (b)) each a producer folder of a composed domain."""
    sdir = Path(sdir)
    path = sdir / "composition.yaml"
    rel = "composition.yaml"
    if "domains" not in data:
        return [f"{rel}: present without domains: in scenario.yaml (the composition record "
                "goes with domains:)"] if path.is_file() else []
    found, out = check_domains_entries(data, catalog_root)
    if not path.is_file():
        out.append(f"{rel}: missing file (the composition record, required with domains:)")
        return out
    content = _load_yaml(path, rel, out, strict=True)
    if content is None:
        return out
    check_against_schema(content, template_schema("composition.yaml"), rel, out=out)
    placeholders(content, rel, out=out)
    if not isinstance(content, dict):
        return out
    listed = [e for e in data.get("domains") or [] if isinstance(e, dict)]
    ids = [e.get("id") for e in listed]
    recorded = content.get("domains")
    if isinstance(recorded, list):
        rec_ids = [e.get("id") if isinstance(e, dict) else None for e in recorded]
        if rec_ids != ids:
            out.append(f"{rel}: domains: {rec_ids} are not scenario.yaml's domains: {ids}, "
                       "in its order")
        for entry, rec in zip(listed, recorded):
            if not isinstance(rec, dict) or rec.get("id") != entry.get("id"):
                continue
            p = f"{rel}: domains[{rec.get('id')}]"
            _unknown_keys(rec, DOMAINS_ENTRY_KEYS + ("lands_with",), p,
                          "a composition domains: entry", out)
            for key in ("variant", "at"):
                if rec.get(key) != entry.get(key):
                    out.append(f"{p}.{key}: {rec.get(key)!r} is not scenario.yaml's "
                               f"{entry.get(key)!r}")
            declared = found.get(rec.get("id"), (None, {}))[1].get("lands_with")
            if rec.get("lands_with") != declared:
                out.append(f"{p}.lands_with: {rec.get('lands_with')!r}, but the domain "
                           f"declares {declared!r} (present exactly for a domain declaring it)")
    order = content.get("order")
    if isinstance(order, list):
        if sorted(map(str, order)) != sorted(map(str, ids)) or len(order) != len(set(order)):
            out.append(f"{rel}: order: {order} does not list every domain of domains: once")
        place = {d: i for i, d in enumerate(order)}
        for did, (_, ddata) in found.items():
            requires = ddata.get("requires")
            core = requires[0] if isinstance(requires, list) and requires else None
            if core in place and did in place and place[did] < place[core]:
                out.append(f"{rel}: order: part {did} before its core {core}")
    derive = content.get("derive")
    for i, step in enumerate(derive if isinstance(derive, list) else []):
        if not isinstance(step, dict):
            continue                         # reported against the template
        did = step.get("domain")
        p = f"{rel}: derive[{did if isinstance(did, str) else i}]"
        declared = found.get(did, (None, {}))[1].get("derive") if did in found else None
        if did not in found:
            out.append(f"{p}.domain: {did!r} is not a domain of domains:")
        elif not isinstance(declared, dict):
            out.append(f"{p}: {did} declares no derive (a derivation only for a domain "
                       "shipping data/derive.sql)")
        elif sorted(map(str, step.get("after") or [])) != sorted(map(str, declared.get("after")
                                                                     or [])):
            out.append(f"{p}.after: {step.get('after')} is not {did}'s declared "
                       f"{declared.get('after')}")
        after = step.get("after") if isinstance(step.get("after"), list) else []
        for other in after:
            if other not in found:
                out.append(f"{p}.after: {other!r} is not a domain of domains:")
            elif isinstance(order, list) and other in order and did in order \
                    and order.index(did) < order.index(other):
                out.append(f"{rel}: order: {did}'s derivation before {other}, whose load it "
                           "reads")
    keys = content.get("keys")
    for part, names in keys.items() if isinstance(keys, dict) else ():
        p = f"{rel}: keys.{part}"
        if part not in found or "requires" not in found[part][1]:
            out.append(f"{p}: not a part of domains:")
        if not (isinstance(names, list) and names and all(isinstance(n, str) for n in names)):
            out.append(f"{p}: not a non-empty list of the core's range and function names")
    scale = content.get("scale")
    if isinstance(scale, dict):
        _unknown_keys(scale, ("checked", "note"), f"{rel}: scale", "scale", out)
        if "checked" in scale and not isinstance(scale["checked"], bool):
            out.append(f"{rel}: scale.checked: {scale['checked']!r} is not true or false")
    check_left_out(content, found, catalog_root, rel, out)
    return out


def _check_composition(data, sdir, catalog_root, out):
    out.extend(m for m in check_composition(data, sdir, catalog_root) if m not in out)


def base_part(part):
    """A purpose part's base part (capture W4 item 0): `source` for
    `source_<w>`, `runner` for `runner_<w>`, the part itself for a part of
    PURPOSE_PARTS; None for anything else."""
    if part in PURPOSE_PARTS:
        return part
    m = EXTRA_PART_RE.match(part) if isinstance(part, str) else None
    return m.group(1) if m else None


def is_database_part(part):
    """`source`, `source_<w>` or `target`."""
    return base_part(part) in DATABASE_PARTS


def is_runner_part(part):
    """`runner` or `runner_<w>`."""
    return base_part(part) == RUNNER_PART


def _parts_text():
    return f"{', '.join(PURPOSE_PARTS)}, " + ", ".join(f"{b}_<w>" for b in EXTRA_PARTS)


def _check_purposes(data, by_name, creates, sdir, catalog_root, out):
    """purposes: each a purpose of the catalog, its parts mapped exactly, to
    nodes of the right role and locations, and every job of the purpose on
    the node of the runner part that runs it, a pg_cron job on none (master
    spec 6.1, 6.9; W1 item 1; v0.5 capture W4 item 0)."""
    label = "scenario.yaml"
    entries = data.get("purposes")
    seen = []
    for i, entry in enumerate(entries if isinstance(entries, list) else []):
        if not isinstance(entry, dict):
            continue
        pid = entry.get("id")
        p = f"{label}: purposes[{_item_label(entry, i)}]"
        if pid in seen:
            out.append(f"{p}: purpose {pid} listed more than once")
            continue
        seen.append(pid)
        purpose, problem, missing = _find_catalog_unit("purpose", pid, catalog_root)
        out.extend(m for m in missing if m not in out)
        if problem:
            out.append(f"{p}.id: {problem}")
        if purpose is None:
            continue
        declared = [k for k in _dict(purpose.get("parts")) if base_part(k) is not None]
        parts = entry.get("parts")
        if not isinstance(parts, dict):
            continue                         # reported against the template
        for part in declared:
            if part not in parts:
                out.append(f"{p}.parts.{part}: missing (purpose {pid} declares it)")
        for part, value in parts.items():
            if part not in declared:
                out.append(f"{p}.parts.{part}: not a part purpose {pid} declares "
                           f"({', '.join(declared)})")
            elif is_database_part(part):
                problem = _location_problem(value, by_name, creates)
                if problem:
                    out.append(f"{p}.parts.{part}: {problem}")
            elif value not in by_name:
                out.append(f"{p}.parts.{part}: {value} is not a node")
            elif part in THIRD_PARTY_PARTS and (part == "partner" or _v05_shaped(data)):
                if value not in _third_party_nodes(data):
                    out.append(f"{p}.parts.{part}: {value} is not a node a third_parties: entry "
                               "lists (from v0.5 a receiver and a partner are declared third "
                               "parties; master spec 12.1)")
            elif by_name[value].get("role") != PART_ROLES[base_part(part)]:
                out.append(f"{p}.parts.{part}: {value} is not a node of role "
                           f"{PART_ROLES[base_part(part)]} (its role is "
                           f"{by_name[value].get('role')})")
        placed = domain_locations(data)
        for part, _ in purpose_ddl(purpose):
            if part in parts and parts[part] not in placed:
                out.append(f"{p}.parts.{part}: {parts[part]}: purpose {pid}'s ddl.{part} runs "
                           "only in a database a domains: entry's at: holds; for a database no "
                           "domain holds, its DDL stays in the node's data file (capture W3 "
                           "addendum, item 6 (e))")
        for part in declared:
            runner = by_name.get(parts.get(part)) if is_runner_part(part) else None
            if runner is not None and runner.get("role") == PART_ROLES[RUNNER_PART]:
                _check_purpose_jobs(purpose, pid, part, runner, sdir, f"{p}.parts.{part}", out)
                _check_purpose_http(purpose, pid, part, runner, sdir, f"{p}.parts.{part}", out)
        _check_purpose_ops(data, purpose, pid, parts, p, out)


def _runner_jobs(purpose, part):
    """The purpose's jobs runner part `part` runs: those naming it, and, for
    `runner`, those naming no part (v0.4's one runner)."""
    return [j for j in purpose.get("jobs") or [] if isinstance(j, dict)
            and j.get("method") != PG_CRON_METHOD
            and j.get("part", RUNNER_PART) == part]


def _check_purpose_jobs(purpose, pid, part, runner, sdir, p, out):
    """Every job runner part `part` runs has an entry of that name and key in
    its node's jobs.yaml (its key in queries.yaml: the jobs' own check); a
    pg_cron job, run in a database part, has none there (capture W4 item
    0)."""
    rel, path = _seed_path(runner, sdir, "jobs.yaml")
    name = runner.get("name")
    own = _runner_jobs(purpose, part)
    if path is None:
        if own:
            out.append(f"{p}: {name} seeds no jobs.yaml to run purpose {pid}'s jobs")
        return
    try:
        content = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError):
        return                               # reported with the scheduler's files
    jobs = {j.get("name"): j for j in _dict(content).get("jobs") or []
            if isinstance(j, dict)} if isinstance(_dict(content).get("jobs"), list) else {}
    for job in purpose.get("jobs") or []:
        if isinstance(job, dict) and job.get("method") == PG_CRON_METHOD \
                and job.get("name") in jobs:
            out.append(f"{p}: {name}'s jobs.yaml ({rel}) has job {job['name']}, purpose {pid}'s "
                       f"{PG_CRON_METHOD} job, which runs in its database part "
                       f"{job.get('part')}, scheduled by its ddl:, never on a runner (capture "
                       "W4 item 0)")
    for job in own:
        jname, key = job.get("name"), job.get("key")
        if jname not in jobs:
            out.append(f"{p}: {name}'s jobs.yaml ({rel}) has no job {jname} (a job of purpose "
                       f"{pid})")
        elif jobs[jname].get("key") != key:
            out.append(f"{p}: {name}'s jobs.yaml ({rel}): job {jname} has key "
                       f"{jobs[jname].get('key')}, but purpose {pid}'s job {jname} has key {key}")


def _check_governance(data, nodes, by_name, creates, sdir, out, third_nodes=frozenset()):
    """governance: its files, its classes both ways, their locations,
    readers and outbound flows (master spec 6.1, 6.9, 11.3, 11.4; W1 item
    1), none on a third party's node (`third_nodes`, spec D469); and the
    bastion's data-policy.md mapped to its policy, none without
    governance: (spec D223)."""
    label = "scenario.yaml"
    gov = data.get("governance")
    policy = _dict(gov).get("policy")
    for node in nodes:
        if node.get("role") != "bastion":
            continue
        mapped = _dict(node.get("seed_files")).get(POLICY_SEED_FILE)
        p = f"{label}: nodes[{node.get('name')}].seed_files.{POLICY_SEED_FILE}"
        if not isinstance(gov, dict):
            if POLICY_SEED_FILE in _dict(node.get("seed_files")):
                out.append(f"{p}: a scenario without governance: hands the players no data "
                           "policy, so its bastion maps none (spec D223)")
        elif mapped is None:
            out.append(f"{p}: missing (a scenario with governance: maps the bastion's "
                       f"{POLICY_SEED_FILE} to governance.policy {policy}; spec D223)")
        elif isinstance(policy, str) and mapped != policy:
            out.append(f"{p}: {mapped}, not governance.policy {policy} (spec D223)")
    if not isinstance(gov, dict):
        return
    used = None
    for key in ("policy", "classification"):
        rel = gov.get(key)
        if not isinstance(rel, str):
            continue                         # reported against the template
        path = _inside(sdir, rel)
        if path is None or not path.is_file():
            out.append(f"{rel}: missing file ({label} governance.{key})")
        elif key == "classification":
            used = check_classification(path, rel, out)
    classes = gov.get("classes")
    if not isinstance(classes, dict):
        return                               # reported against the template
    for cls in sorted(used or ()):
        if cls != UNRESTRICTED_CLASS and cls not in classes:
            out.append(f"{label}: governance.classes: no entry for class {cls}, which "
                       f"{gov['classification']} uses (master spec 6.1)")
    roles = set().union(*(c.roles for c in creates.values())) if creates else set()
    for cls, rules in classes.items():
        p = f"{label}: governance.classes.{cls}"
        if cls not in CLASSES:
            out.append(f"{p}: {cls} is not a class ({', '.join(CLASSES)}; master spec 11.2)")
        if not isinstance(rules, dict):
            continue                         # reported against the template
        _check_class_rules(rules, p, by_name, creates, roles, out, third_nodes)


def _third_party_location(value, third_nodes):
    """The refusal of a governance: location (or outbox) `value` on a third
    party's node (spec D469), or None."""
    node = value.partition("/")[0] if isinstance(value, str) else None
    if node not in third_nodes:
        return None
    return (f"{value}: {node} is a third party's node: the customer's governance holds no "
            "location there; what it sends the partner is an outbound flow (master spec 10.2, "
            "spec D469)")


def _check_class_rules(rules, p, by_name, creates, roles, out, third_nodes=frozenset()):
    locations = rules.get("locations")
    unrestricted = locations == "any"
    if unrestricted:
        for key in ("readers", "outbound", "separation"):
            if key in rules:
                out.append(f"{p}.{key}: refused with locations: any (the class is not "
                           "restricted)")
    elif isinstance(locations, list) and locations:
        for value in locations:
            problem = _third_party_location(value, third_nodes) \
                or _location_problem(value, by_name, creates)
            if problem:
                out.append(f"{p}.locations: {problem}")
        if "readers" not in rules:
            out.append(f"{p}.readers: missing (required unless locations is any; may be [])")
    elif "locations" in rules and locations is not None and locations != []:
        out.append(f"{p}.locations: {locations!r} is not a non-empty list of locations "
                   "<node>/<database> or the word any")
    if "separation" in rules and rules["separation"] != "instance":
        out.append(f"{p}.separation: {rules['separation']!r} is not instance (the only "
                   "separation; master spec 11.4)")
    readers = rules.get("readers")
    if "readers" in rules and not isinstance(readers, list):
        out.append(f"{p}.readers: not a list of roles")
    for role in readers if isinstance(readers, list) and not unrestricted else []:
        if role in RESERVED_DB_ROLES:
            out.append(f"{p}.readers: {role} is one of the game's own roles, never a reader")
        elif role not in roles:
            out.append(f"{p}.readers: {role} is not a role a data file of the scenario creates "
                       f"(CREATE ROLE {role})")
    outbound = rules.get("outbound")
    if "outbound" in rules and not isinstance(outbound, list):
        out.append(f"{p}.outbound: not a list of flows")
    labels = []
    for i, flow in enumerate(outbound if isinstance(outbound, list) and not unrestricted
                             else []):
        if not isinstance(flow, dict):
            continue
        to = flow.get("to")
        fp = f"{p}.outbound[{to if isinstance(to, str) else i}]"
        if "to" in flow and not (isinstance(to, str) and RECEIVER_LABEL_RE.match(to)):
            out.append(f"{fp}.to: {to!r} is not a receiver's label ([a-z][a-z0-9-]*)")
        elif to in labels:
            out.append(f"{fp}.to: {to} receives the class more than once")
        labels.append(to)
        outbox = flow.get("outbox")
        if "outbox" in flow:
            location, sep, table = outbox.rpartition("/") if isinstance(outbox, str) \
                else ("", "", "")
            problem = None if sep and SQL_NAME_RE.match(table) and "/" in location \
                else f"{outbox!r} is not <node>/<database>/<table>"
            problem = problem or _third_party_location(outbox, third_nodes) \
                or _location_problem(location, by_name, creates)
            if problem:
                out.append(f"{fp}.outbox: {problem}")


def _check_crontabs(nodes, creates, sdir, out):
    """A seeded crontab and its crontab_roles (master spec 6.1, 7.2; W1
    items 0, 1 and 8): crontab_roles exactly on a node seeding a crontab,
    each a customer role the node's own data file creates; each entry's
    times in the cron subset render can shift, no @ form."""
    label = "scenario.yaml"
    for node in nodes:
        name = node.get("name")
        p = f"{label}: nodes[{name}].crontab_roles"
        seeds = "crontab" in _dict(node.get("seed_files"))
        if "crontab_roles" in node and not seeds:
            out.append(f"{p}: the node seeds no crontab (no crontab in its seed_files), so it "
                       "names no crontab role (master spec 6.1)")
        elif seeds and "crontab_roles" not in node:
            out.append(f"{p}: missing (the node seeds a crontab: the customer roles it connects "
                       "as, may be []; master spec 6.1, 7.2)")
        roles = node.get("crontab_roles")
        if "crontab_roles" in node and not isinstance(roles, list):
            out.append(f"{p}: not a list of roles")
        created = creates.get(name)
        seen = []
        for role in roles if isinstance(roles, list) and seeds else []:
            if not (isinstance(role, str) and DB_ROLE_RE.match(role)):
                out.append(f"{p}: {role!r} is not a role name ([a-z_][a-z0-9_]{{0,40}})")
                continue
            if role in seen:
                out.append(f"{p}: {role} listed more than once")
            seen.append(role)
            if role in RESERVED_DB_ROLES or role.startswith("pg_"):
                out.append(f"{p}: {role} is reserved ({', '.join(RESERVED_DB_ROLES)}, pg_*); a "
                           "crontab connects as a customer role")
            elif created is None or role not in created.roles:
                where = f"its data file ({created.file})" if created else "it has no data file"
                if created is not None and created.sources != [created.file]:
                    where = f"read: {', '.join(created.sources)}"
                out.append(f"{p}: {role} is not a role node {name}'s own data file creates "
                           f"({where}; CREATE ROLE {role})")
        rel, path = _seed_path(node, sdir, "crontab")
        if path is not None:
            _check_crontab_entries(rel, path, out)


def _check_crontab_entries(rel, path, out):
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        out.append(f"{rel}: cannot be read: {exc}")
        return
    for number, line in enumerate(text.splitlines(), 1):
        entry = line.strip()
        if not entry or entry.startswith("#") or re.match(r"[A-Za-z_][A-Za-z0-9_]*\s*=", entry):
            continue                         # blank, comment, environment setting
        if entry.startswith("@"):
            out.append(f"{rel}: line {number}: {entry.split()[0]}: no @ form in a crontab; five "
                       "time fields render can shift (v0.4 capture W1 item 0)")
            continue
        fields = entry.split(None, 5)
        if len(fields) < 6:
            out.append(f"{rel}: line {number}: not a crontab entry (five time fields, then the "
                       "command)")
            continue
        problem = _cron_problem(" ".join(fields[:5]))
        if problem:
            out.append(f"{rel}: line {number}: {problem}")


def _conf_text_value(value):
    """A postgresql.conf value without its quotes."""
    value = (value or "").strip()
    if len(value) >= 2 and value[0] == value[-1] == "'":
        value = value[1:-1].replace("''", "'")
    return value


def _check_pg_cron(nodes, creates, sdir, out):
    """A data file creating pg_cron belongs to a node whose seed
    postgresql.conf preloads it, and cron.database_name names a database
    that data file creates (master spec 7.2; W1 item 0)."""
    for node in nodes:
        name = node.get("name")
        created = creates.get(name)
        if created is None or not created.pg_cron:
            continue
        rel, path = _seed_path(node, sdir, "postgresql.conf")
        if path is None:
            out.append(f"{created.file}: creates the extension pg_cron, but node {name} seeds no "
                       "postgresql.conf to preload it (master spec 7.2)")
            continue
        settings = read_conf_settings(path.read_text(encoding="utf-8"))
        preload = [lib.strip() for lib in
                   _conf_text_value(settings.get("shared_preload_libraries")).split(",")]
        if "pg_cron" not in preload:
            out.append(f"{created.file}: creates the extension pg_cron, but node {name}'s seed "
                       f"postgresql.conf ({rel}) does not preload it (shared_preload_libraries; "
                       "master spec 7.2)")
        database = _conf_text_value(settings.get("cron.database_name"))
        if "cron.database_name" not in settings:
            out.append(f"{rel}: cron.database_name: missing (node {name}'s data file creates "
                       "pg_cron; it names a database that data file creates, master spec 7.2)")
        elif database not in created.databases:
            out.append(f"{rel}: cron.database_name: {database} is not a database node {name}'s "
                       f"data file ({created.file}) creates (master spec 7.2)")


def _check_v04(data, nodes, creates, sdir, catalog_root, out):
    """v0.4's scenario keys: domain:, purposes:, governance:, crontab_roles,
    and a data file's pg_cron. `creates`: node_creates of each node (v0.5 W2
    item 1); pg_cron reads the node's own data file."""
    by_name = {n.get("name"): n for n in nodes}
    _check_domain(data, catalog_root, out)
    _check_purposes(data, by_name, creates, sdir, catalog_root, out)
    _check_governance(data, nodes, by_name, creates, sdir, out,
                      third_party_nodes(data, sdir, catalog_root))
    _check_crontabs(nodes, creates, sdir, out)
    _check_pg_cron(nodes, _data_files(nodes, sdir), sdir, out)


# --- The scheduler's files (master spec 7.1; capture W1 of v0.3, item 7) ---

SCHEDULER_FILES = ("queries.yaml", "schedule.yaml", "jobs.yaml")
QUERY_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
ISOLATION_LEVELS = ("read committed", "repeatable read", "serializable")
GENERATORS = ("int", "decimal", "choice", "sequence", "now")
DRIVERS = ("sql/postgresql", "http")      # http: v0.5 capture W1 item 3
TARGET_RE = re.compile(r"^([a-z]([a-z0-9-]{0,61}[a-z0-9])?):([0-9]+)/([A-Za-z_][A-Za-z0-9_$-]*)$")
DB_ROLE_RE = re.compile(r"^[a-z_][a-z0-9_]{0,40}$")
RESERVED_DB_ROLES = ("postgres", "dba", "monitoring", "gm_check", "pgbouncer_lookup",
                     "replicator")    # replicator: the standby's (v0.5 W1 items 0, 6; D350)
RATE_RE = re.compile(r"^([0-9]+(?:\.[0-9]+)?)/(s|min|h)$")
ARRIVALS = ("poisson", "even")
BUILDER_RE = re.compile(r"^builders/([A-Za-z0-9_][A-Za-z0-9_.-]*):([A-Za-z_][A-Za-z0-9_]*)$")
SCRIPT_RE = re.compile(r"^scripts/([A-Za-z0-9_][A-Za-z0-9_.-]*):([A-Za-z_][A-Za-z0-9_]*)$")
SCRIPT_CONNECTION_RE = re.compile(r"^[a-z][a-z0-9_]*$")   # a script's connection names (W1 item 7)
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
HOURS_RE = re.compile(r"^([0-9]{2})(?:-([0-9]{2}))?$")
DAYS_RE = re.compile(r"^([a-z]{3})(?:-([a-z]{3}))?$")
SCHEDULE_KEYS = ("intensity", "connections", "streams", "shapes", "timeline")
CONNECTION_KEYS = ("driver", "target", "role", "pool")
STREAM_KEYS = ("key", "connection", "rate", "arrivals", "shape", "concurrency")
CHANGE_KEYS = ("at", "stream", "set")
SET_KEYS = ("key", "rate", "connection")
JOB_KEYS = ("name", "key", "connection", "connections", "at", "timezone_offset")


def _check_scheduler_files(data, nodes, faults, minimum, sdir, out, http=None):
    """A scheduler node's queries.yaml, builders/, schedule.yaml and
    jobs.yaml, in scenario time (master spec 7.1, normative; W1 item 7;
    D168); their templates are the format skill's."""
    names = {n.get("name") for n in nodes}
    for node in nodes:
        if not is_scheduler_node(node):
            continue
        loaded = {}
        for fname in SCHEDULER_FILES:
            rel, path = _seed_path(node, sdir, fname)
            if path is not None:            # a missing file is reported with the seed files
                loaded[fname] = (rel, _load_yaml(path, rel, out))
        builders = _dict(node.get("seed_files")).get("builders/")
        folder = _inside(sdir, builders) if isinstance(builders, str) else None
        builders = (str(builders).rstrip("/"), folder) if folder is not None and folder.is_dir() \
            else None
        scripts = _dict(node.get("seed_files")).get("scripts/")
        folder = _inside(sdir, scripts) if isinstance(scripts, str) else None
        scripts = (str(scripts).rstrip("/"), folder) if folder is not None and folder.is_dir() \
            else None
        keys = None
        script_keys = set()
        if loaded.get("queries.yaml", (None, None))[1] is not None:
            keys = _check_queries(*loaded["queries.yaml"], builders, out, scripts)
            script_keys = _script_keys(loaded["queries.yaml"][1])
        connections = None
        if loaded.get("schedule.yaml", (None, None))[1] is not None:
            connections = _check_schedule(*loaded["schedule.yaml"], keys, names, data, minimum,
                                          out, script_keys, http)
        if loaded.get("jobs.yaml", (None, None))[1] is not None:
            _check_jobs(*loaded["jobs.yaml"], keys, connections, node, data, faults, out,
                        script_keys)
        _check_drivers(loaded, out)


def _script_keys(content):
    """The keys of a repository's script entries (master spec 7.1)."""
    queries = _dict(_dict(content).get("queries"))
    return {k for k, v in queries.items() if isinstance(v, dict) and "script" in v}


def _unknown_keys(value, allowed, p, what, out):
    for key in value:
        if key not in allowed:
            out.append(f"{p}.{key}: not a key of {what} ({', '.join(allowed)})")


def _without_sql(value):
    """A copy without `sql` values, whose < and > are operators, not
    placeholders."""
    if isinstance(value, dict):
        return {k: _without_sql(v) for k, v in value.items() if k != "sql"}
    if isinstance(value, list):
        return [_without_sql(v) for v in value]
    return value


def _check_queries(rel, content, builders, out, scripts=None):
    """The query repository; returns its keys, or None when unusable.
    `builders` and `scripts`: (shown path, folder) of the node's seed
    folders, or None."""
    check_against_schema(content, template_schema("queries.yaml"), rel, out=out)
    placeholders(_without_sql(content), rel, out=out)
    queries = _dict(content).get("queries")
    if not isinstance(queries, dict):
        if isinstance(content, dict) and queries is not None:
            out.append(f"{rel}: queries: not a map of key -> query, pool, sequence or builder")
        return None
    for key, value in queries.items():
        p = f"{rel}: queries.{key}"
        if not (isinstance(key, str) and QUERY_KEY_RE.match(key)):
            out.append(f"{p}: {key!r} is not a key ([a-z0-9][a-z0-9._-]*)")
        if isinstance(value, list):
            if not value:
                out.append(f"{p}: a pool lists at least one query")
            for i, item in enumerate(value):
                _check_query(item, f"{p}[{i}]", ("sql", "params", "transaction", "weight"), out)
        elif isinstance(value, dict) and "call" in value:
            _check_call(value, p, builders, out)
        elif isinstance(value, dict) and "builder" in value:
            _check_builder(value, p, builders, out)
        elif isinstance(value, dict) and "script" in value:
            _check_builder(value, p, scripts, out, kind="script")
        elif isinstance(value, dict) and "steps" in value:
            _unknown_keys(value, ("steps", "transaction"), p, "a sequence", out)
            steps = value["steps"]
            if not (isinstance(steps, list) and steps):
                out.append(f"{p}.steps: not a non-empty list of steps")
            for i, step in enumerate(steps if isinstance(steps, list) else []):
                _check_query(step, f"{p}.steps[{i}]", ("sql", "params"), out)
            if "transaction" in value:
                _check_transaction(value["transaction"], f"{p}.transaction", out)
        elif isinstance(value, dict) and "sql" in value:
            _check_query(value, p, ("sql", "params", "transaction"), out)
        else:
            out.append(f"{p}: not a query (sql), a pool (a list of queries), a sequence "
                       "(steps), a builder (builder), a script (script) or a call (call)")
    return set(queries)


def _check_query(query, p, allowed, out):
    if not isinstance(query, dict):
        out.append(f"{p}: not a query (sql, optional params)")
        return
    what = "a pool's query" if "weight" in allowed else \
        "a step" if "transaction" not in allowed else "a query"
    _unknown_keys(query, allowed, p, what, out)
    sql = query.get("sql")
    if "sql" not in query:
        out.append(f"{p}.sql: missing")
    elif not (isinstance(sql, str) and sql.strip()):
        out.append(f"{p}.sql: not a statement")
    if "params" in query:
        params = query["params"]
        if not isinstance(params, dict):
            out.append(f"{p}.params: not a map of name -> generator")
        for name, generator in params.items() if isinstance(params, dict) else ():
            _check_generator(generator, f"{p}.params.{name}", out)
    if "transaction" in query and "transaction" in allowed:
        _check_transaction(query["transaction"], f"{p}.transaction", out)
    if "weight" in query and not (_is_int(query["weight"]) and query["weight"] > 0):
        out.append(f"{p}.weight: {query['weight']!r} is not a positive integer")


def _check_generator(generator, p, out):
    """{int: [lo, hi]}, {decimal: [lo, hi, places]}, {choice: [..]} or the
    weighted {choice: {value: weight, ..}} (v0.5 W1 item 3), {sequence:
    [start, step]}, {now: utc} (W1 item 7)."""
    if not (isinstance(generator, dict) and len(generator) == 1
            and next(iter(generator)) in GENERATORS):
        out.append(f"{p}: {generator!r} is not a generator ({{int: [lo, hi]}}, {{decimal: [lo, "
                   "hi, places]}}, {choice: [..]}, {choice: {value: weight}}, {sequence: [start, "
                   "step]}, {now: utc})")
        return
    kind, args = next(iter(generator.items()))
    ok = True
    if kind == "int":
        ok = isinstance(args, list) and len(args) == 2 and all(map(_is_int, args)) \
            and args[0] <= args[1]
        form = "[lo, hi], integers, lo <= hi"
    elif kind == "decimal":
        ok = isinstance(args, list) and len(args) == 3 and all(map(_is_number, args[:2])) \
            and args[0] <= args[1] and _is_int(args[2]) and args[2] >= 0
        form = "[lo, hi, places], lo <= hi, places a whole number of digits"
    elif kind == "choice" and isinstance(args, dict):
        ok = bool(args) and all(_is_int(w) and w >= 1 for w in args.values())
        form = ("a weighted choice: a non-empty map of values to weights, each a whole number "
                "at least 1 (relative, not summing to 100; v0.5 W1 item 3)")
    elif kind == "choice":
        ok = isinstance(args, list) and bool(args) \
            and not any(isinstance(a, (list, dict)) for a in args)
        form = "a non-empty list of values, or a map of values to weights"
    elif kind == "sequence":
        ok = isinstance(args, list) and len(args) == 2 and all(map(_is_int, args)) \
            and args[1] != 0
        form = "[start, step], integers, step not 0"
    else:
        ok = args == "utc"
        form = "utc"
    if not ok:
        out.append(f"{p}.{kind}: {args!r} is not {form}")


def _check_transaction(transaction, p, out):
    if not isinstance(transaction, dict):
        out.append(f"{p}: not {{isolation, hold}}")
        return
    _unknown_keys(transaction, ("isolation", "hold"), p, "a transaction", out)
    if transaction.get("isolation") not in ISOLATION_LEVELS:
        out.append(f"{p}.isolation: {transaction.get('isolation')!r} is not one of "
                   f"{', '.join(ISOLATION_LEVELS)}")
    if "hold" in transaction:
        try:
            parse_duration(transaction["hold"])
        except ValueError as exc:
            out.append(f"{p}.hold: {exc}")


def _check_builder(value, p, folder_info, out, kind="builder"):
    """builders/<file>:<function> (a builder) or scripts/<file>:<function>
    (a transformer script, master spec 7.1): a file of the node's seed folder
    of that name defining the function at its top level."""
    folder_name = "builders" if kind == "builder" else "scripts"
    _unknown_keys(value, (kind, "options"), p, f"a {kind}", out)
    if "options" in value and not isinstance(value["options"], dict):
        out.append(f"{p}.options: not a map")
    ref = value.get(kind)
    m = (BUILDER_RE if kind == "builder" else SCRIPT_RE).match(ref) \
        if isinstance(ref, str) else None
    if m is None:
        out.append(f"{p}.{kind}: {ref!r} is not {folder_name}/<file>:<function>")
        return
    fname, function = m.groups()
    if folder_info is None:
        out.append(f"{p}.{kind}: {ref}, but the node has no {folder_name}/ seed folder")
        return
    rel, folder = folder_info
    path = folder / fname
    if not path.is_file():
        out.append(f"{p}.{kind}: {ref}: {rel}/{fname} does not exist")
        return
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
        out.append(f"{rel}/{fname}: cannot be parsed as Python: {' '.join(str(exc).split())}")
        return
    if not any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == function
               for n in tree.body):
        out.append(f"{p}.{kind}: {ref}: {rel}/{fname} defines no function {function} at its "
                   "top level")


def _check_rate(rate, p, out):
    m = RATE_RE.match(rate) if isinstance(rate, str) else None
    if m is None or float(m.group(1)) <= 0:
        out.append(f"{p}: {rate!r} is not a rate (<number>/s, /min or /h, positive)")


def _check_schedule(rel, content, keys, names, data, minimum, out, script_keys=(), http=None):
    """schedule.yaml in scenario time; returns its connection names, or None
    when unusable."""
    check_against_schema(content, template_schema("schedule.yaml"), rel, out=out)
    placeholders(content, rel, out=out)
    if not isinstance(content, dict):
        return None
    for key in content:
        if key not in SCHEDULE_KEYS:
            out.append(f"{rel}: {key}: not a key of a schedule ({', '.join(SCHEDULE_KEYS)}); "
                       "the game's seed is render's")
    if "intensity" in content and not (_is_number(content["intensity"])
                                       and content["intensity"] > 0):
        out.append(f"{rel}: intensity: {content['intensity']!r} is not a positive number")
    connections = _dict(content.get("connections"))
    for name, conn in connections.items():
        _check_connection(conn, f"{rel}: connections.{name}", names, out, http)
    shapes = content.get("shapes")
    if "shapes" in content and not isinstance(shapes, dict):
        out.append(f"{rel}: shapes: not a map of name -> shape")
    for name, shape in _dict(shapes).items():
        _check_shape(shape, f"{rel}: shapes.{name}", out)
    streams = content.get("streams")
    initial = []
    for i, stream in enumerate(streams if isinstance(streams, list) else []):
        if not isinstance(stream, dict):
            continue                         # reported against the template
        p = f"{rel}: streams[{stream.get('key', i)}]"
        _unknown_keys(stream, STREAM_KEYS, p, "a stream", out)
        key = stream.get("key")
        if key in initial:
            out.append(f"{p}: another stream starts with key {key}; a stream is known by its "
                       "initial key, unique on the node")
        initial.append(key)
        _check_key_ref(key, keys, f"{p}.key", out)
        if key in script_keys:
            out.append(f"{p}.key: {key} is a script key, which runs only as a job (jobs.yaml; "
                       "master spec 7.1)")
        if "connection" in stream and stream["connection"] not in connections:
            out.append(f"{p}.connection: {stream['connection']} is not a connection of the "
                       "schedule")
        if "rate" in stream:
            _check_rate(stream["rate"], f"{p}.rate", out)
        if "arrivals" in stream and stream["arrivals"] not in ARRIVALS:
            out.append(f"{p}.arrivals: {stream['arrivals']} is not {' or '.join(ARRIVALS)}")
        if "shape" in stream and stream["shape"] not in _dict(shapes):
            out.append(f"{p}.shape: {stream['shape']} is not a shape of the schedule")
        if "concurrency" in stream and not (_is_int(stream["concurrency"])
                                            and stream["concurrency"] > 0):
            out.append(f"{p}.concurrency: {stream['concurrency']!r} is not a positive integer")
    timeline = content.get("timeline")
    for i, change in enumerate(timeline if isinstance(timeline, list) else []):
        if isinstance(change, dict):
            _check_change(change, f"{rel}: timeline[{i}]", keys, connections, initial, data,
                          minimum, out, script_keys)
    return set(connections)


def _check_key_ref(key, keys, p, out):
    if keys is not None and key is not None and key not in keys:
        out.append(f"{p}: {key} is not a key of the node's queries.yaml")


def _check_connection(conn, p, names, out, http=None):
    if not isinstance(conn, dict):
        return                               # reported against the template
    if conn.get("driver") == "http":
        _check_http_connection(conn, p, http or HttpContext(set(names or ())), out)
        return
    _unknown_keys(conn, CONNECTION_KEYS, p, "a connection", out)
    if "driver" in conn and conn["driver"] not in DRIVERS:
        out.append(f"{p}.driver: {conn['driver']} is not a known driver ({', '.join(DRIVERS)})")
    target = conn.get("target")
    m = TARGET_RE.match(target) if isinstance(target, str) else None
    if "target" in conn and m is None:
        out.append(f"{p}.target: {target!r} is not <node>:<port>/<database>")
    elif m is not None:
        if m.group(1) not in names:
            out.append(f"{p}.target: {target}: {m.group(1)} is not a node of the topology")
        if not _is_port(int(m.group(3))):
            out.append(f"{p}.target: {target}: {m.group(3)} is not a port")
    role = conn.get("role")
    if "role" not in conn and conn.get("driver") == "sql/postgresql":
        out.append(f"{p}.role: missing (an sql/postgresql connection's role)")
    if "role" in conn:
        if not (isinstance(role, str) and DB_ROLE_RE.match(role)):
            out.append(f"{p}.role: {role!r} is not a role name ([a-z_][a-z0-9_]{{0,40}})")
        elif role in RESERVED_DB_ROLES or role.startswith("pg_"):
            out.append(f"{p}.role: {role} is reserved ({', '.join(RESERVED_DB_ROLES)}, pg_*); "
                       "the scheduler connects as an application role")
    pool = conn.get("pool")
    if "pool" in conn and not (
            isinstance(pool, dict) and len(pool) == 1
            and (_is_int(pool.get("size")) and pool["size"] > 0
                 or pool.get("per-call") is True)):
        out.append(f"{p}.pool: {pool!r} is not {{size: N}} (N a positive integer) or "
                   "{per-call: true}")


def _check_hours(hours, p, out):
    """"HH" or "HH-HH" -> multiplier, covering 00 to 23 exactly once."""
    if not (isinstance(hours, dict) and hours):
        out.append(f"{p}: not a map of hours -> multiplier")
        return
    counts = [0] * 24
    for span, multiplier in hours.items():
        m = HOURS_RE.match(span) if isinstance(span, str) else None
        lo, hi = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (None, None)
        if not isinstance(span, str):
            out.append(f"{p}: {span!r}: hours are quoted strings, \"HH\" or \"HH-HH\" (unquoted, "
                       "YAML reads them as numbers)")
            continue
        if m is None or not lo <= hi <= 23:
            out.append(f"{p}: {span!r} is not an hour or a range of hours (00 to 23, never "
                       "wrapping)")
            continue
        if not (_is_number(multiplier) and multiplier >= 0):
            out.append(f"{p}.{span}: {multiplier!r} is not a multiplier (a number, at least 0)")
        for hour in range(lo, hi + 1):
            counts[hour] += 1
    _coverage([f"{h:02d}" for h in range(24)], counts, "hour", p,
              "a shape covers 00 to 23 exactly once", out)


def _coverage(names, counts, what, p, rule, out):
    missing = [n for n, c in zip(names, counts) if c == 0]
    twice = [n for n, c in zip(names, counts) if c > 1]
    if missing:
        out.append(f"{p}: {what}(s) {', '.join(missing)} not covered ({rule})")
    if twice:
        out.append(f"{p}: {what}(s) {', '.join(twice)} covered more than once ({rule})")


def _check_shape(shape, p, out):
    if not (isinstance(shape, dict) and len(shape) == 1 and next(iter(shape)) in ("hours",
                                                                                 "days")):
        out.append(f"{p}: a shape is {{hours: ...}} or {{days: ...}}")
        return
    if "hours" in shape:
        _check_hours(shape["hours"], f"{p}.hours", out)
        return
    days = shape["days"]
    if not (isinstance(days, dict) and days):
        out.append(f"{p}.days: not a map of days -> {{hours: ...}}")
        return
    counts = [0] * 7
    for span, value in days.items():
        m = DAYS_RE.match(span) if isinstance(span, str) else None
        ends = [m.group(1), m.group(2) or m.group(1)] if m else []
        if not ends or not all(d in WEEKDAYS for d in ends) \
                or WEEKDAYS.index(ends[0]) > WEEKDAYS.index(ends[1]):
            out.append(f"{p}.days: {span!r} is not a day or a range of days ({' '.join(WEEKDAYS)}"
                       ", never wrapping)")
            continue
        for day in range(WEEKDAYS.index(ends[0]), WEEKDAYS.index(ends[1]) + 1):
            counts[day] += 1
        if not (isinstance(value, dict) and set(value) == {"hours"}):
            out.append(f"{p}.days.{span}: not {{hours: ...}}")
            continue
        _check_hours(value["hours"], f"{p}.days.{span}.hours", out)
    _coverage(list(WEEKDAYS), counts, "day", f"{p}.days",
              "a weekly shape covers mon to sun exactly once", out)


def _check_change(change, p, keys, connections, streams, data, minimum, out, script_keys=()):
    """A timeline change: before hand-over, no further before it than the
    aging minimum (master spec 7.1)."""
    _unknown_keys(change, CHANGE_KEYS, p, "a timeline change", out)
    at = change.get("at")
    m = HANDOVER_MOMENT_RE.match(at) if isinstance(at, str) else None
    if "at" in change and at != "T0" and m is None:
        out.append(f"{p}.at: {at!r} is not T0 or handover-<N>h (N a whole number of hours, at "
                   "least 1: before hand-over, never at or after it)")
    elif m is not None and minimum is not None and int(m.group(1)) * 3600 > minimum:
        out.append(f"{p}.at: {at} is further before hand-over than aging.minimum "
                   f"{data['aging']['minimum']}")
    if "stream" in change and change["stream"] not in streams:
        out.append(f"{p}.stream: {change['stream']} is not a stream of the schedule (a stream "
                   "is named by its initial key)")
    values = change.get("set")
    if not isinstance(values, dict):
        return                               # reported against the template
    _unknown_keys(values, SET_KEYS, f"{p}.set", "a change", out)
    _check_key_ref(values.get("key"), keys, f"{p}.set.key", out)
    if values.get("key") in script_keys:
        out.append(f"{p}.set.key: {values['key']} is a script key, which runs only as a job (a "
                   "timeline change would make it a stream's; master spec 7.1)")
    if "rate" in values:
        _check_rate(values["rate"], f"{p}.set.rate", out)
    if "connection" in values and values["connection"] not in connections:
        out.append(f"{p}.set.connection: {values['connection']} is not a connection of the "
                   "schedule")


def _check_job_connections(job, p, keys, connections, script_keys, out):
    """Exactly one of connection: (every job but a script key's) and
    connections: (a script key's job: script name -> a connection of the
    schedule); master spec 7.1, W1 item 7."""
    key = job.get("key")
    if keys is None or key not in keys:
        if ("connection" in job) == ("connections" in job):
            out.append(f"{p}: exactly one of connection: and connections: (connections: for a "
                       "script key's job only)")
    elif key in script_keys:
        if "connection" in job:
            out.append(f"{p}.connection: {key} is a script key, whose job names connections: "
                       "instead (master spec 7.1)")
        if "connections" not in job:
            out.append(f"{p}.connections: missing (the job of script key {key} names each of "
                       "the script's connections; master spec 7.1)")
    else:
        if "connections" in job:
            out.append(f"{p}.connections: only a script key's job names connections: ({key} is "
                       "not a script key); it names one connection:")
        if "connection" not in job:
            out.append(f"{p}.connection: missing (every job but a script key's names one "
                       "connection of the schedule)")
    if connections is not None and "connection" in job \
            and job["connection"] not in connections:
        out.append(f"{p}.connection: {job['connection']} is not a connection of the node's "
                   "schedule.yaml")
    conns = job.get("connections")
    if "connections" in job and not (isinstance(conns, dict) and conns):
        out.append(f"{p}.connections: not a non-empty map of the script's connection name -> a "
                   "connection of the schedule")
    for name, conn in conns.items() if isinstance(conns, dict) else ():
        if not (isinstance(name, str) and SCRIPT_CONNECTION_RE.match(name)):
            out.append(f"{p}.connections.{name}: {name!r} is not a script's connection name "
                       "([a-z][a-z0-9_]*)")
        if connections is not None and conn not in connections:
            out.append(f"{p}.connections.{name}: {conn} is not a connection of the node's "
                       "schedule.yaml")


def _cron_values(field_text, lo, hi, steps):
    """Whether a cron field is a comma list of numbers in lo..hi (and, with
    steps, *, */n, a-b and a-b/n)."""
    for item in field_text.split(","):
        m = re.fullmatch(r"(\*|([0-9]+)(?:-([0-9]+))?)(?:/([0-9]+))?", item)
        if m is None:
            return False
        if not steps and (m.group(1) == "*" or m.group(3) is not None or m.group(4)):
            return False
        if m.group(4) is not None and int(m.group(4)) < 1:
            return False
        if m.group(2) is not None:
            a, b = int(m.group(2)), int(m.group(3) or m.group(2))
            if not lo <= a <= b <= hi:
                return False
    return True


def _cron_hour_ok(hour):
    """An hour field render can shift (v0.4 capture W1 item 0, spec D219):
    *, or a comma list of n, a-b (a <= b), */s or a-b/s (s >= 1), 0 to 23."""
    if hour == "*":
        return True
    for item in hour.split(","):
        m = re.fullmatch(r"(?:\*|([0-9]+)-([0-9]+))/([0-9]+)|([0-9]+)-([0-9]+)|([0-9]+)", item)
        if m is None:
            return False
        a, b, step, c, d, n = m.groups()
        if step is not None and int(step) < 1:
            return False
        lo, hi = (a, b) if a is not None else (c, d) if c is not None else (n, n)
        if lo is not None and not 0 <= int(lo) <= int(hi) <= 23:
            return False
    return True


def _cron_problem(at):
    """Why a cron expression (a job's `at`, a crontab entry's times, a
    purpose job's cadence) is outside the subset render can shift (v0.3
    capture W1 item 7, widened by v0.4's item 0), or None."""
    if not isinstance(at, str):
        return f"{at!r} is not a quoted cron expression"
    fields = at.split()
    if len(fields) != 5:
        return f"{at!r} is not a 5-field cron expression"
    minute, hour, dom, month, dow = fields
    if not _cron_values(minute, 0, 59, True):
        return (f"{at!r}: minute {minute} is not a numeric cron form (*, 5, 0-30, */15, 1,31, "
                "0-30/10) within 0-59")
    if not _cron_hour_ok(hour):
        return (f"{at!r}: hour {hour} is not *, or a comma list of n, a-b, */s or a-b/s within "
                "0-23 (a <= b, never wrapping; s >= 1)")
    if dom != "*" or month != "*":
        return f"{at!r}: day of month and month are * (render shifts the hour only)"
    if dow != "*":
        if not _cron_values(dow, 0, 6, False):
            return f"{at!r}: day of week {dow} is not *, a number or a list of numbers (0-6)"
        if not re.fullmatch(r"[0-9]+", hour):
            return f"{at!r}: a day of week needs a single-number hour (it is {hour})"
    return None


def _check_jobs(rel, content, keys, connections, node, data, faults, out, script_keys=()):
    """jobs.yaml in scenario time: no timezone:, a timezone_offset only where
    a fault instance's seed change edits jobs.yaml (spec D168)."""
    check_against_schema(content, template_schema("jobs.yaml"), rel, out=out)
    placeholders(content, rel, out=out)
    jobs = _dict(content).get("jobs")
    offset_fault = any(
        isinstance(i, dict) and i.get("node") == node.get("name") and i.get("id") in faults
        and _dict(faults[i["id"]].data.get("injection")).get("kind") == "seed-file"
        and any(_dict(c).get("file") == "jobs.yaml"
                for c in _dict(faults[i["id"]].data.get("injection")).get("seed_changes") or [])
        for i in data.get("fault_instances") or [])
    seen = set()
    for i, job in enumerate(jobs if isinstance(jobs, list) else []):
        if not isinstance(job, dict):
            continue                         # reported against the template
        p = f"{rel}: jobs[{_item_label(job, i)}]"
        for key in job:
            if key == "timezone":
                out.append(f"{p}.timezone: a scenario's job carries no timezone: (its at is "
                           "scenario time; the wrong-time-zone fault writes timezone_offset, "
                           "spec D168)")
            elif key not in JOB_KEYS:
                out.append(f"{p}.{key}: not a key of a job ({', '.join(JOB_KEYS)})")
        if job.get("name") in seen:
            out.append(f"{p}: duplicate job name")
        seen.add(job.get("name"))
        _check_key_ref(job.get("key"), keys, f"{p}.key", out)
        _check_job_connections(job, p, keys, connections, script_keys, out)
        if "at" in job:
            problem = _cron_problem(job["at"])
            if problem:
                out.append(f"{p}.at: {problem}")
        if "timezone_offset" in job:
            offset = job["timezone_offset"]
            if not (_is_int(offset) and offset != 0):
                out.append(f"{p}.timezone_offset: {offset!r} is not a non-zero whole number of "
                           "hours")
            elif not offset_fault:
                out.append(f"{p}.timezone_offset: only on a node where a fault instance's seed "
                           "change edits jobs.yaml (the wrong-time-zone fault, spec D168)")


# --- v0.5: options, standbys, third parties, HTTP, api nodes (build plan chunk 6a;
# --- master spec 6.2 to 6.5, 7.1, 7.2, 10.2, 15; capture W1 items 0 to 6, W1-w to
# --- W1-z, W2 items 0 and 1; spec D350, D353, D354, D358, D360, D363) ---

MONITORING_OPTION = "monitoring"
# v1.4 (capture W1 §1.2, spec D902/D905): a brick's option that runs on those
# engines only.
OPTION_ENGINES = {("postgres", "plpgsql"): ("19",)}
# v1.4 (capture W1 §1.3): the keys `module_material:` may hold.
MODULE_OPTIONS = ("plpgsql",)
OWNERS_HOST = "owners"              # the owners' browsers: a hostname, never a node or a party
PARTNERS_DATABASE = "partners"      # the partners' database (W2 item 0)
PARTNER_PREFIX_RE = re.compile(r"^[a-z][a-z0-9]{0,15}$")      # W2 item 0
THIRD_PARTY_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")        # an id, a hostname (W1 item 2)
THIRD_PARTY_ROLES = ("inbound", "outbound", "round-trip")
API_BRICK = "api"
API_PORT = 8000                     # an api node's, and an alias's (W1 item 5)
HTTP_CREDENTIAL_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")    # the scheduler's (W1-y)
PUBLIC_CREDENTIAL = "public"        # a purpose's value for a public endpoint, never a name (D354)
HTTP_TARGET_RE = re.compile(r"^([a-z0-9][a-z0-9.-]*):([0-9]{1,5})$")
HTTP_TIMEOUT_RE = re.compile(r"^([0-9]+)s$")
HTTP_CONNECTION_FORM = ("driver", "target", "credential", "pool", "timeout")
CALL_RE = re.compile(r"^(GET|POST|PUT|PATCH|DELETE) (/[\x21-\x7e]*)$")
PATH_NAME_RE = re.compile(r"%\(([A-Za-z_][A-Za-z0-9_]*)\)s")
PATH_PERCENT_RE = re.compile(r"%(?!\([A-Za-z_][A-Za-z0-9_]*\)s|[0-9A-Fa-f]{2})")
REPLICATION_HBA = ("host", "replication", "replicator", "samenet", "scram-sha-256")
GM_HBA_LINES = (("local", "all", "postgres", "peer"), ("local", "replication", "postgres", "peer"),
                ("local", "all", "gm_check", "scram-sha-256"), REPLICATION_HBA)
CLOSING_HBA = ("host", "all", "all", "all", "reject")
REGISTER_SEED_FILE = "data-register.md"   # the bastion's register handout (master spec 6.4)
REGISTER_DIFF_KEYS = ("entry", "field", "true", "handed_out")
PARTNERS_SEED_FILE = "partners.md"  # the bastion's optional seed file, the partners (master spec 7.3)
# The partners' credentials handed over with partners.md (spec D365, D433; W4
# item 1): `{{credential:<name>}}`, which the bastion's entrypoint replaces by
# the mounted http_<name>.
CREDENTIAL_PLACEHOLDER_RE = re.compile(r"\{\{credential:([^{}\s]*)\}\}")
PARTNERS_BACKEND_CREDENTIAL = "partners_backend"   # the partners' back end's ticks (W2 item 1)
# Cold storage's read endpoint: the hostname it is served under is the one
# third party the bastion's web front routes to, its console (master spec 7.3,
# spec D363; W4 item 1).
CONSOLE_ENDPOINT = "coldstore_manifests"
# A monitoring brick's seed file naming the postgres nodes it reads (W2 items 1 and 5)
MONITOR_SEEDS = {"postgres-exporter": "exporter.conf", "pgwatch": "sources.yaml",
                 "health-check": "health.yaml"}


@dataclass
class ThirdParties:
    """What scenario.yaml's third_parties: declares (master spec 6.2, 10.2),
    with the partners' shared nodes serving the owners alone (spec D421)."""
    nodes: set = field(default_factory=set)        # every node an entry lists (+ D421's)
    hostnames: set = field(default_factory=set)    # of the entries listing nodes (the aliases)
    api_node: object = None                        # the partners' api node, when one
    db_node: object = None                         # the partners' postgres node, when one
    owners_alone: bool = False                     # api_node serves owners alone (D421)


# The partners' shared scheduler and api nodes when they serve the owners'
# route alone (spec D421): the build plan's names for chunk 11's nodes
# (partners/shared/nodes.yaml), found by name since no third_parties: entry
# lists them.
PARTNERS_BACKEND_NODE = "partners-backend"
PARTNERS_API_NODE = "partners-api"
OWNERS_ROUTE = "partners/owners"    # a domain's producers/partners/owners/ (spec D369)


@dataclass
class OwnersAlone:
    """The partners' shared nodes serving a composed domain's owners' route
    alone (spec D421): partners-backend its scheduler material, partners-api
    its endpoints. A node is None when it is not fit (missing, of another
    brick or not no-access); problems names each, as scenario.yaml's."""
    scheduler: object = None
    api: object = None
    routes: list = field(default_factory=list)     # the composed owners' folders, as shown
    problems: list = field(default_factory=list)


def node_brick_id(node):
    """A node's brick id: from the mapping the loader reads (`brick: {id:
    api, version: 0.1.0}`, _check_node), or from the `api@0.1.0` shorthand
    (compose's fixtures); None for neither."""
    brick = node.get("brick") if isinstance(node, dict) else None
    if isinstance(brick, dict):
        return brick.get("id") if isinstance(brick.get("id"), str) else None
    return brick.split("@", 1)[0] if isinstance(brick, str) else None


def _owners_routes(data, left_out, catalog_root):
    """The composed domains' owners' folders (domain and variant layers), as
    shown from the catalog, none composition.yaml's left_out: names."""
    domains = data.get("domains")
    entries = [e for e in domains if isinstance(e, dict)] if isinstance(domains, list) else []
    variants = {e.get("id"): e.get("variant") for e in entries}
    catalog = Path(catalog_root)
    routes = []
    for entry in entries:
        did = entry.get("id")
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)) \
                or (did, OWNERS_ROUTE) in left_out:
            continue
        try:
            ddata = _dict(yaml.safe_load((catalog / "domains" / did / "domain.yaml")
                                         .read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue                         # reported by the domains: check
        requires = ddata.get("requires")
        core = requires[0] if isinstance(requires, list) and requires else did
        roots = [Path("domains") / did / "producers"]
        if isinstance(variants.get(core), str):
            roots.append(Path("domains") / did / "variants" / variants[core] / "producers")
        for root in roots:
            if (catalog / root / OWNERS_ROUTE).is_dir():
                routes.append(f"{(root / OWNERS_ROUTE).as_posix()}/")
    return routes


def owners_alone_nodes(data, left_out=frozenset(), catalog_root=REPO_ROOT):
    """The partners' shared nodes when the only partner material the
    scheduler and api nodes could carry is a composed domain's owners' route
    (spec D421; build plan chunk 31): with no third_parties: entry listing a
    scheduler or api node, and a composed domain's producers/partners/owners/
    (either layer, not left out), the no-access nodes partners-backend (a
    scheduler node) and partners-api (an api node). OwnersAlone, its problems
    naming a node missing, of another brick or not no-access; None in any
    other case (every rule as before). The one source of these nodes for
    compose and the loader; any other partner folder stays refused there."""
    data = _dict(data)
    nodes = data.get("nodes")
    by_name = {n.get("name"): n for n in nodes if isinstance(n, dict)} \
        if isinstance(nodes, list) else {}
    entries = data.get("third_parties")
    for entry in entries if isinstance(entries, list) else []:
        listed = _dict(entry).get("nodes")
        for name in listed if isinstance(listed, list) else []:
            if isinstance(name, str) and \
                    node_brick_id(by_name.get(name)) in (SCHEDULER_BRICK, API_BRICK):
                return None                  # the entries' shared nodes, as before
    routes = _owners_routes(data, left_out, catalog_root)
    if not routes:
        return None
    found = OwnersAlone(routes=routes)
    label = "scenario.yaml"
    why = (f"the owners' route ({', '.join(routes)}) goes onto the partners' shared nodes "
           f"{PARTNERS_BACKEND_NODE} and {PARTNERS_API_NODE}, as no third_parties: entry lists "
           "a scheduler or api node (spec D421)")
    for attr, name, brick in (("scheduler", PARTNERS_BACKEND_NODE, SCHEDULER_BRICK),
                              ("api", PARTNERS_API_NODE, API_BRICK)):
        node = by_name.get(name)
        if node is None:
            found.problems.append(f"{label}: nodes: no node {name}: {why}")
        elif node_brick_id(node) != brick:
            found.problems.append(f"{label}: nodes[{name}]: brick {node_brick_id(node)}, not "
                                  f"{brick}: {why}")
        elif node.get("write_policy") != "no-access":
            found.problems.append(f"{label}: nodes[{name}]: write_policy "
                                  f"{node.get('write_policy')}, not no-access: {why}, out of "
                                  "the players' reach (master spec 10.2)")
        else:
            setattr(found, attr, name)
    return found


@dataclass
class HttpContext:
    """What an HTTP connection's target may name (W2 item 1): a node, or an
    alias (an api node's host other than its name, or a third party's
    hostname on the partners' node); an api node or an alias on port 8000."""
    nodes: set
    aliases: set = field(default_factory=set)
    api_nodes: set = field(default_factory=set)
    third_party_nodes: set = field(default_factory=set)
    consoles: set = field(default_factory=set)      # hostnames serving CONSOLE_ENDPOINT (W4 item 1)


def register_diff_true(item):
    """The true value of an answer key's register_diff item (master spec
    6.8): under the key PyYAML reads a bare `true:` as, boolean True, or
    under a quoted "true" (spec D353); None when it has neither. The one
    accessor every reader shares (chunks 17, 23)."""
    if not isinstance(item, dict):
        return None
    for key, value in item.items():
        if key is True:
            return value
    return item.get("true")


def _register_diff_keys(item):
    """An item's keys, the boolean True read as "true"."""
    return ["true" if key is True else key for key in item]


def _node_options(node):
    options = node.get("options")
    return [o for o in options if isinstance(o, str)] if isinstance(options, list) else []


def brick_options(brick_data):
    """The option names a brick declares (brick.yaml options:, master spec 6.5)."""
    options = brick_data.get("options")
    return [o.get("name") for o in options if isinstance(o, dict)] \
        if isinstance(options, list) else []


def _check_node_options(node, brick, p, out):
    """options: a non-empty list of unique names the brick declares (W1 item 2)."""
    label = "scenario.yaml"
    options = node.get("options")
    declared = brick_options(brick.data)
    if not (isinstance(options, list) and options):
        out.append(f"{label}: {p}.options: {options!r} is not a non-empty list of option names "
                   "(absent: no option; master spec 6.2)")
        return
    seen = []
    for option in options:
        if option in seen:
            out.append(f"{label}: {p}.options: {option} listed more than once")
            continue
        seen.append(option)
        if option not in declared:
            offers = f"it declares {', '.join(map(str, declared))}" if declared \
                else "it declares none"
            out.append(f"{label}: {p}.options: {option} is not an option of brick {brick.id} "
                       f"{brick.version} ({offers}; brick.yaml options:, master spec 6.5)")
            continue
        engines = OPTION_ENGINES.get((brick.id, option))
        if engines is None:
            continue
        pair = getattr(brick, "pair", None)
        if pair:
            out.append(f"{label}: {p}.options: {option} runs on engine {' or '.join(engines)} "
                       f"only (master spec 5.2), but the node runs the pair image "
                       f"{brick.engine}-{pair}")
        elif brick.engine not in engines:
            out.append(f"{label}: {p}.options: {option} runs on engine {' or '.join(engines)} "
                       f"only (master spec 5.2), but the node runs engine {brick.engine}")


def _check_fault_options(data, label, out):
    """requires_option and option_absent (master spec 6.4): option names,
    never both naming one option."""
    for key in ("requires_option", "option_absent"):
        if key in data and not (isinstance(data[key], str) and SQL_NAME_RE.match(data[key])):
            out.append(f"{label}: {key}: {data[key]!r} is not an option name")
    if "requires_option" in data and data.get("requires_option") == data.get("option_absent"):
        out.append(f"{label}: option_absent: {data['option_absent']} is also requires_option: a "
                   "fault needs an option or plants its absence, never both")


def _seed_yaml(node, sdir, fname):
    """A node's seed YAML file as loaded, or None (its problems are reported
    where the file is checked)."""
    rel, path = _seed_path(node, sdir, fname)
    if path is None:
        return None
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None


def _check_third_parties(data, nodes, bricks, out, sdir=None, catalog_root=REPO_ROOT):
    """third_parties: (_listed_third_parties), and with no entry listing a
    scheduler or api node, the partners' shared nodes serving a composed
    domain's owners' route alone (owners_alone_nodes, spec D421): both among
    the third parties' nodes for every out-of-reach check, partners-api the
    partners' api node, serving exactly owners. Returns ThirdParties."""
    third = _listed_third_parties(data, nodes, bricks, out)
    owners = owners_alone_nodes(data, left_out_of(_composition_content(sdir)), catalog_root)
    if owners is not None:
        out.extend(owners.problems)
        third.nodes |= {n for n in (owners.scheduler, owners.api) if n is not None}
        if owners.api is not None:
            third.api_node, third.owners_alone = owners.api, True
    return third


def _listed_third_parties(data, nodes, bricks, out):
    """third_parties: (master spec 6.2, 10.2; W1 item 2, W2 items 0 and 1):
    ids and hostnames, each listed node a node with write_policy no-access
    (on a brick declaring it: the node's own check), one api node and one
    postgres node shared by every partner. Returns ThirdParties."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    third = ThirdParties()
    entries = data.get("third_parties")
    if entries is None:
        return third
    if not (isinstance(entries, list) and entries):
        out.append(f"{label}: third_parties: not a non-empty list of third parties (absent: "
                   "none)")
        return third
    ids, hosts, kinds = [], [], {}
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue                         # reported against the template
        p = f"{label}: third_parties[{entry.get('id', i)}]"
        tid, host = entry.get("id"), entry.get("hostname")
        for key, value, seen in (("id", tid, ids), ("hostname", host, hosts)):
            if key not in entry:
                continue
            if not (isinstance(value, str) and THIRD_PARTY_NAME_RE.match(value)):
                out.append(f"{p}.{key}: {value!r} is not [a-z][a-z0-9-]*")
            elif value == OWNERS_HOST:
                out.append(f"{p}.{key}: {OWNERS_HOST} is reserved: the owners' browsers' "
                           "hostname, no third party (master spec 10.2, W2 item 0)")
            elif key == "hostname" and value in by_name:
                out.append(f"{p}.hostname: {value} is a node's name: an alias equal to a node "
                           "name would shadow it on the one network (W1 item 2)")
            elif value in seen:
                out.append(f"{p}.{key}: {value} is another third party's {key}")
            seen.append(value)
        if "role" in entry and entry["role"] not in THIRD_PARTY_ROLES:
            out.append(f"{p}.role: {entry['role']!r} is not one of {', '.join(THIRD_PARTY_ROLES)}")
        listed = entry.get("nodes")
        if "nodes" in entry and not (isinstance(listed, list)
                                     and all(isinstance(n, str) for n in listed)):
            out.append(f"{p}.nodes: not a list of node names (may be [])")
            continue
        for name in listed or []:
            node = by_name.get(name)
            if node is None:
                out.append(f"{p}.nodes: {name} is not a node")
                continue
            third.nodes.add(name)
            if node.get("write_policy") != "no-access":
                out.append(f"{p}.nodes: node {name} has write_policy "
                           f"{node.get('write_policy')}, not no-access: a third party's nodes "
                           "are out of the players' reach (master spec 10.2)")
            brick = bricks.get(name)
            if brick is not None:
                kinds.setdefault(brick.id, set()).add(name)
        if listed and isinstance(host, str):
            third.hostnames.add(host)
    for kind, attr in ((API_BRICK, "api_node"), (POSTGRES_BRICK, "db_node")):
        found = sorted(kinds.get(kind, ()))
        if len(found) > 1:
            out.append(f"{label}: third_parties: {len(found)} {kind} nodes ({', '.join(found)}): "
                       f"every partner shares one {kind} node (master spec 10.2)")
        elif found:
            setattr(third, attr, found[0])
    return third


def _api_files(nodes, bricks, sdir, out):
    """node name -> its seed api.yaml as loaded strictly (an api node,
    master spec 6.5, W1 item 5), for each api node whose file loads."""
    apis = {}
    for node in nodes:
        brick = bricks.get(node.get("name"))
        if brick is None or brick.id != API_BRICK:
            continue
        rel, path = _seed_path(node, sdir, "api.yaml")
        if path is None:
            continue                         # reported with the seed files
        content = _load_yaml(path, rel, out, strict=True)
        if content is None:
            continue
        if not isinstance(content, dict):
            out.append(f"{rel}: top level: not a mapping (endpoints, connections)")
            continue
        apis[node.get("name")] = (rel, content)
    return apis


def _api_hosts(content):
    hosts = []
    for entry in _dict(_dict(content).get("endpoints")).values():
        for host in _dict(entry).get("hosts") or []:
            if isinstance(host, str) and host not in hosts:
                hosts.append(host)
    return hosts


def _http_context(nodes, bricks, third, apis):
    names = {n.get("name") for n in nodes}
    aliases = set(third.hostnames)
    for name, (_, content) in apis.items():
        aliases.update(h for h in _api_hosts(content) if h != name)
    api_nodes = {n for n, b in bricks.items() if b.id == API_BRICK}
    consoles = {h for n, (_, content) in apis.items() if n in third.nodes
                for h in _dict(_dict(_dict(content).get("endpoints")).get(CONSOLE_ENDPOINT))
                .get("hosts") or [] if isinstance(h, str)}
    return HttpContext(names, aliases - names, api_nodes, set(third.nodes), consoles - names)


def _http_target_problem(target, http):
    m = HTTP_TARGET_RE.match(target) if isinstance(target, str) else None
    if m is None:
        return f"{target!r} is not <host>:<port>"
    host, port = m.group(1), int(m.group(2))
    if not _is_port(port):
        return f"{target}: {port} is not a port"
    if host not in http.nodes and host not in http.aliases:
        return (f"{target}: {host} is neither a node of the topology nor an alias (a third "
                "party's hostname, or owners, on the partners' api node; W2 item 1)")
    if (host in http.api_nodes or host in http.aliases) and port != API_PORT:
        return f"{target}: {host} is an api node or an alias, which answers on port {API_PORT}"
    return None


def _credential_problem(credential):
    if not (isinstance(credential, str) and HTTP_CREDENTIAL_RE.match(credential)):
        return f"{credential!r} is not a credential name ([a-z][a-z0-9_]{{0,62}})"
    if credential == PUBLIC_CREDENTIAL:
        return (f"{PUBLIC_CREDENTIAL} is never a credential's name: an HTTP connection to a public "
                "endpoint has no credential (spec D354)")
    return None


def _check_http_connection(conn, p, http, out):
    """An http connection (W1 item 3; the scheduler's own refusals, W1-y):
    target <host>:<port>, optional credential, pool a positive integer,
    optional timeout <n>s, 1 to 60; no role."""
    if "role" in conn:
        out.append(f"{p}.role: an http connection has no role (its credential, if any; W1 "
                   "item 3)")
    _unknown_keys({k: v for k, v in conn.items() if k != "role"}, HTTP_CONNECTION_FORM, p,
                  "an http connection", out)
    if "target" in conn:
        problem = _http_target_problem(conn["target"], http)
        if problem:
            out.append(f"{p}.target: {problem}")
    if "credential" in conn:
        problem = _credential_problem(conn["credential"])
        if problem:
            out.append(f"{p}.credential: {problem}")
    if "pool" in conn and not (_is_int(conn["pool"]) and conn["pool"] > 0):
        out.append(f"{p}.pool: {conn['pool']!r} is not a positive integer (kept-alive "
                   "connections)")
    if "timeout" in conn:
        m = HTTP_TIMEOUT_RE.match(conn["timeout"]) if isinstance(conn["timeout"], str) else None
        if m is None or not 1 <= int(m.group(1)) <= 60:
            out.append(f"{p}.timeout: {conn['timeout']!r} is not <n>s, 1s to 60s")


def _check_call(value, p, builders, out):
    """A call (W1 item 3; the scheduler's CallEntry, W1-y): "<METHOD>
    <path>", its params generators holding every %(name)s of the path, and
    with a builder only those."""
    _unknown_keys(value, ("call", "params", "builder", "options"), p, "a call", out)
    call = value.get("call")
    m = CALL_RE.match(call) if isinstance(call, str) else None
    if m is None:
        out.append(f'{p}.call: {call!r} is not "<METHOD> <path>" (GET, POST, PUT, PATCH or '
                   "DELETE; the path absolute, without spaces)")
        return
    path = m.group(2)
    if "#" in path or PATH_PERCENT_RE.search(path):
        out.append(f"{p}.call: in the path, a % is %(name)s or a %XX escape, and no #")
    names = PATH_NAME_RE.findall(path)
    params = value.get("params", {})
    if not isinstance(params, dict):
        out.append(f"{p}.params: not a map of name -> generator")
        params = {}
    for name, generator in params.items():
        _check_generator(generator, f"{p}.params.{name}", out)
    for name in names:
        if name not in params:
            out.append(f"{p}.params: no parameter for the path's %({name})s")
    if "builder" in value:
        _check_builder({k: v for k, v in value.items() if k in ("builder", "options")}, p,
                       builders, out)
        extra = sorted(str(n) for n in params if n not in names)
        if extra:
            out.append(f"{p}.params: with a builder, params holds only the path's names, not "
                       f"{', '.join(extra)}")
    elif "options" in value:
        out.append(f"{p}.options: only with a builder")


def _check_drivers(loaded, out):
    """A call key runs on an http connection and every other key on a SQL
    one, in each stream and its timeline changes; a job's one connection:
    names no http connection and runs no call (the scheduler's
    driver_problems, W1-y)."""
    q_rel, queries = loaded.get("queries.yaml", (None, None))
    s_rel, schedule = loaded.get("schedule.yaml", (None, None))
    j_rel, jobs = loaded.get("jobs.yaml", (None, None))
    repo = _dict(_dict(queries).get("queries"))
    calls = {k for k, v in repo.items() if isinstance(v, dict) and "call" in v}
    conns = _dict(_dict(schedule).get("connections"))
    http = {n for n, c in conns.items() if _dict(c).get("driver") == "http"}
    streams = _dict(schedule).get("streams")
    timeline = _dict(schedule).get("timeline")
    changes = [c for c in timeline if isinstance(c, dict)] if isinstance(timeline, list) else []
    for stream in streams if isinstance(streams, list) else []:
        if not isinstance(stream, dict):
            continue
        initial = stream.get("key")
        sets = [_dict(c.get("set")) for c in changes if c.get("stream") == initial]
        keys = [initial] + [s["key"] for s in sets if "key" in s]
        names = [stream.get("connection")] + [s["connection"] for s in sets if "connection" in s]
        for key in dict.fromkeys(k for k in keys if k in repo):
            for name in dict.fromkeys(n for n in names if n in conns):
                if key in calls and name not in http:
                    out.append(f"{s_rel}: streams[{initial}]: key {key} is a call, but runs on "
                               f"connection {name}, which is not an http connection")
                elif key not in calls and name in http:
                    out.append(f"{s_rel}: streams[{initial}]: key {key} is not a call, but runs "
                               f"on connection {name}, an http connection")
    entries = _dict(jobs).get("jobs")
    for i, job in enumerate(entries if isinstance(entries, list) else []):
        if not isinstance(job, dict) or "connection" not in job:
            continue
        p = f"{j_rel}: jobs[{_item_label(job, i)}]"
        if job.get("key") in calls:
            out.append(f"{p}.key: {job['key']} is a call: a call runs only in a stream (W1-y)")
        elif job["connection"] in http:
            out.append(f"{p}.connection: {job['connection']} is an http connection: a job with "
                       "connection: runs SQL; an http connection is a stream's or a script's "
                       "(W1-y)")


def _hba_text_lines(node, sdir):
    rel, path = _seed_path(node, sdir, "pg_hba.conf")
    if path is None:
        return rel, None
    try:
        return rel, list(_hba_lines(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return rel, None


def _check_standbys(nodes, bricks, sdir, out):
    """standby_of (master spec 6.2, 7.1; W1 items 2 and 6): a postgres node
    whose primary is a postgres node that is no standby; no data: entry; the
    primary's seed pg_hba.conf carries the replication line."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    primaries = {}
    for node in nodes:
        if "standby_of" not in node:
            continue
        name, primary = node.get("name"), node.get("standby_of")
        p = f"{label}: nodes[{name}].standby_of"
        brick = bricks.get(name)
        if brick is not None and brick.id != POSTGRES_BRICK:
            out.append(f"{p}: node {name} runs {brick.id}: only a postgres node is a standby")
        if brick is not None and brick.pair is not None:
            out.append(f"{p}: node {name} is on a pair image (pair {brick.pair}): a pair node is "
                       "no standby (spec D796)")
        if bricks.get(primary) is not None and bricks[primary].pair is not None:
            out.append(f"{p}: {primary} is on a pair image (pair {bricks[primary].pair}): a pair "
                       "node has no standby (spec D796)")
        if primary == name:
            out.append(f"{p}: names the node itself")
        elif primary not in by_name:
            out.append(f"{p}: {primary} is not a node")
        elif bricks.get(primary) is not None and bricks[primary].id != POSTGRES_BRICK:
            out.append(f"{p}: {primary} runs {bricks[primary].id}, not postgres")
        elif by_name[primary].get("standby_of") is not None:
            out.append(f"{p}: {primary} is itself a standby (standby_of "
                       f"{by_name[primary]['standby_of']}): a standby's primary is no standby")
        else:
            primaries.setdefault(primary, []).append(name)
        if "data" in node:
            out.append(f"{label}: nodes[{name}].data: a standby has no data: entry (cloned from "
                       "its primary after the load; W1 item 2)")
    for primary, standbys in primaries.items():
        rel, lines = _hba_text_lines(by_name[primary], sdir)
        if lines is not None and not any(tuple(f) == REPLICATION_HBA for _, f in lines):
            out.append(f"{rel}: no line {' '.join(REPLICATION_HBA)}: node {primary} is the "
                       f"primary of {', '.join(standbys)} and carries it under its DO NOT "
                       "TAMPER comment (W1 item 6, spec D350)")


def _uri_host(value):
    """The host of a libpq URI or of the exporter's host:port/db form."""
    text = value.strip().strip("'\"")
    for scheme in ("postgresql://", "postgres://"):
        if text.startswith(scheme):
            text = text[len(scheme):]
    text = text.rsplit("@", 1)[-1]
    return re.split(r"[:/?]", text, 1)[0]


def monitor_targets(node, brick, sdir):
    """The hosts a monitoring node's seed reads (W2 items 1 and 5):
    postgres-exporter's exporter.conf DATA_SOURCE_URI, pgwatch's sources.yaml
    (each entry with is_enabled: true, its conn_str, the URI form only;
    pgwatch 6.1.0 watches no other entry), health-check's
    health.yaml (instances[].host). [] for any other brick."""
    fname = MONITOR_SEEDS.get(brick.id)
    if fname is None:
        return []
    if brick.id == "postgres-exporter":
        rel, path = _seed_path(node, sdir, fname)
        if path is None:
            return []
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return []
        hosts = []
        for line in text.splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key.strip() == "DATA_SOURCE_URI" and value.strip():
                hosts.append(_uri_host(value))
        return hosts
    content = _seed_yaml(node, sdir, fname)
    if brick.id == "pgwatch":
        entries = content if isinstance(content, list) else []
        return [_uri_host(e["conn_str"]) for e in entries
                if isinstance(e, dict) and e.get("is_enabled") is True
                and isinstance(e.get("conn_str"), str) and "://" in e["conn_str"]]
    instances = _dict(content).get("instances")
    return [i["host"] for i in instances if isinstance(i, dict) and isinstance(i.get("host"), str)] \
        if isinstance(instances, list) else []


def _check_monitors(data, nodes, bricks, faults, third, sdir, out):
    """A monitoring node's postgres targets choose monitoring, a monitored
    standby's primary too, unless a fault instance planting the option's
    absence has that node as its node; a third party's node is never a
    target (master spec 7.1 item 3, 7.4; W2 item 1)."""
    by_name = {n.get("name"): n for n in nodes}
    gaps = {i.get("node") for i in data.get("fault_instances") or []
            if isinstance(i, dict) and i.get("id") in faults
            and faults[i["id"]].data.get("option_absent") == MONITORING_OPTION}
    for node in nodes:
        name = node.get("name")
        brick = bricks.get(name)
        if brick is None or brick.id not in MONITOR_SEEDS:
            continue
        rel = _dict(node.get("seed_files")).get(MONITOR_SEEDS[brick.id])
        for host in dict.fromkeys(monitor_targets(node, brick, sdir)):
            target = by_name.get(host)
            if target is None:
                continue
            if host in third.nodes:
                out.append(f"{rel}: node {name} ({brick.id}) monitors {host}, a third party's "
                           "node: the partners' nodes are never monitored (master spec 7.4)")
                continue
            tbrick = bricks.get(host)
            if tbrick is None or tbrick.id != POSTGRES_BRICK:
                continue
            checked = [host]
            if target.get("standby_of") in by_name:
                checked.append(target["standby_of"])
            for need in checked:
                if MONITORING_OPTION in _node_options(by_name[need]) or need in gaps \
                        or (need != host and host in gaps):
                    continue
                why = "" if need == host else f", the primary of the standby {host} it monitors,"
                out.append(f"{rel}: node {name} ({brick.id}) monitors {host}, but node "
                           f"{need}{why} does not choose option {MONITORING_OPTION} "
                           f"(options: [{MONITORING_OPTION}]), and no fault instance planting "
                           f"its absence (option_absent: {MONITORING_OPTION}) targets it "
                           "(master spec 7.1 item 3)")


def _check_fault_instance_options(data, nodes, bricks, faults, out):
    """A fault requiring an option targets a node choosing it; one planting
    an option's absence, a node not choosing it; either option one the
    node's brick declares (master spec 6.4)."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    for inst in data.get("fault_instances") or []:
        if not isinstance(inst, dict) or inst.get("id") not in faults:
            continue
        fault = faults[inst["id"]]
        node = by_name.get(inst.get("node"))
        brick = bricks.get(inst.get("node"))
        if node is None or brick is None:
            continue
        p = f"{label}: fault_instances[{inst['id']}].node"
        for key in ("requires_option", "option_absent"):
            option = fault.data.get(key)
            if not isinstance(option, str):
                continue
            if option not in brick_options(brick.data):
                out.append(f"{p}: fault {fault.id} {'requires' if key == 'requires_option' else 'plants the absence of'} "
                           f"option {option}, which brick {brick.id} {brick.version} of node "
                           f"{node.get('name')} does not declare")
            elif key == "requires_option" and option not in _node_options(node):
                out.append(f"{p}: fault {fault.id} requires option {option}, which node "
                           f"{node.get('name')} does not choose (options:; master spec 6.4)")
            elif key == "option_absent" and option in _node_options(node):
                out.append(f"{p}: fault {fault.id} plants the absence of option {option}, which "
                           f"node {node.get('name')} chooses (options:; master spec 6.4)")


def _is_register_fault(fault_data):
    """A register fault: a seed-file change of the bastion's
    data-register.md (master spec 6.4)."""
    changes = _dict(fault_data.get("injection")).get("seed_changes")
    return any(isinstance(c, dict) and c.get("file") == REGISTER_SEED_FILE
               for c in changes if isinstance(changes, list)) if isinstance(changes, list) \
        else False


def _check_register_diff(entry, fault, out):
    """register_diff: (master spec 6.3, 6.8; spec D353): exactly on a register
    fault's instance, non-empty, each item entry, field, true and handed_out
    (true read by register_diff_true, never both forms in one item), or the
    one item {absent: true}."""
    p = f"gm/answer-key.yaml: instances[{entry.get('instance')}].register_diff"
    register = _is_register_fault(fault.data)
    if "register_diff" not in entry:
        if register:
            out.append(f"{p}: missing (fault {fault.id} is a register fault: the entry, the "
                       "field, the true value and the value handed out; master spec 6.3)")
        return
    if not register:
        out.append(f"{p}: fault {fault.id} is no register fault (a seed-file change of the "
                   f"bastion's {REGISTER_SEED_FILE}; master spec 6.4), so its instance takes no "
                   "register_diff")
    diff = entry["register_diff"]
    if not (isinstance(diff, list) and diff):
        out.append(f"{p}: not a non-empty list of items")
        return
    for i, item in enumerate(diff):
        ip = f"{p}[{i}]"
        if not isinstance(item, dict):
            out.append(f"{ip}: not a mapping (entry, field, true, handed_out; or absent: true)")
            continue
        keys = _register_diff_keys(item)
        if keys.count("true") > 1:
            out.append(f"{ip}: true twice, as YAML's boolean key and as \"true\": write one "
                       "(spec D353)")
        if "absent" in item:
            if item["absent"] is not True or len(item) > 1 or len(diff) > 1:
                out.append(f"{ip}: {{absent: true}} is the one item of a register left out, "
                           "alone in register_diff (master spec 6.3)")
            continue
        for key in REGISTER_DIFF_KEYS:
            if key not in keys:
                out.append(f"{ip}.{key}: missing")
        for key in keys:
            if key not in REGISTER_DIFF_KEYS:
                out.append(f"{ip}.{key}: not a key of a register_diff item "
                           f"({', '.join(REGISTER_DIFF_KEYS)}; or absent: true)")


def _check_api_nodes(nodes, bricks, third, apis, http, sdir, out):
    """An api node's api.yaml (master spec 6.5, 7.2; W1 item 5, W1-z, W2
    item 1; spec D345): the keys a fragment may hold (W1-w), at least one
    endpoint, each served by routes/<name>.py and db/<name>.py; its hosts:
    its own name on a node in the players' scope, on the partners' node the
    third parties' hostnames (plus owners) and never its own name, or
    exactly owners when it serves the owners alone (spec D421); its
    credentials named, never public; its connections a schedule's."""
    names = {n.get("name") for n in nodes}
    by_name = {n.get("name"): n for n in nodes}
    for name, (rel, content) in apis.items():
        node = by_name[name]
        _check_api_fragment(rel, content, out)
        for key in content:
            if key not in API_YAML_KEYS:
                out.append(f"{rel}: {key}: not a key of api.yaml ({', '.join(API_YAML_KEYS)})")
        endpoints = content.get("endpoints")
        if not (isinstance(endpoints, dict) and endpoints):
            out.append(f"{rel}: endpoints: not a non-empty mapping (a node's api.yaml serves at "
                       "least one endpoint)")
            endpoints = {}
        folders = {}
        for folder in API_FRAGMENT_FOLDERS:
            seed = _dict(node.get("seed_files")).get(folder + "/")
            path = _inside(sdir, seed) if isinstance(seed, str) else None
            folders[folder] = (str(seed).rstrip("/"), path)
        partners = name == third.api_node
        for ename, entry in endpoints.items():
            p = f"{rel}: endpoints.{ename}"
            if not isinstance(entry, dict):
                continue                     # reported by the fragment's check
            for folder, (shown, path) in folders.items():
                if path is None or not (path / f"{ename}.py").is_file():
                    where = f"{shown}/{ename}.py" if path is not None \
                        else f"{folder}/{ename}.py (the node seeds no {folder}/ folder)"
                    out.append(f"{p}: {where} does not exist (each endpoint is served by "
                               "routes/<name>.py and db/<name>.py; W1 item 5)")
            hosts = [h for h in entry.get("hosts") or [] if isinstance(h, str)] \
                if isinstance(entry.get("hosts"), list) else []
            if partners and name in hosts:
                out.append(f"{p}.hosts: {name} is the partners' node's own name: it answers "
                           "only under the third parties' hostnames and owners (W2 item 1)")
            elif not partners and hosts and hosts != [name]:
                out.append(f"{p}.hosts: {hosts}: a node in the players' scope answers under its "
                           f"own name only ([{name}]; W2 item 1)")
            for cred in entry.get("credentials") or [] \
                    if isinstance(entry.get("credentials"), list) else []:
                problem = _credential_problem(cred)
                if problem and isinstance(cred, str) and SCRIPT_CONNECTION_RE.match(cred):
                    out.append(f"{p}.credentials: {problem}")   # else the fragment's check
        if partners and third.owners_alone:
            served = set(_api_hosts(content)) - {name}
            if endpoints and OWNERS_HOST not in served:
                out.append(f"{rel}: no endpoint answers under {OWNERS_HOST}: the partners' node "
                           "serving the owners alone (no third_parties: entry lists it) serves "
                           f"exactly {OWNERS_HOST} (spec D421)")
            for host in sorted(served - {OWNERS_HOST}):
                out.append(f"{rel}: endpoints answer under {host}: the partners' node serving "
                           "the owners alone (no third_parties: entry lists it) answers under "
                           f"{OWNERS_HOST} only (spec D421)")
        elif partners:
            served = set(_api_hosts(content)) - {name}
            for host in sorted(third.hostnames - served):
                out.append(f"{rel}: no endpoint answers under {host}, a third party's hostname "
                           "(third_parties:): the partners' node serves exactly the hostnames of "
                           f"the entries naming nodes, plus {OWNERS_HOST} (W2 item 1)")
            for host in sorted(served - third.hostnames - {OWNERS_HOST}):
                out.append(f"{rel}: endpoints answer under {host}, which no third_parties: entry "
                           f"naming nodes declares as its hostname (nor {OWNERS_HOST}; W2 item 1)")
        connections = content.get("connections")
        for cname, conn in _dict(connections).items():
            _check_connection(conn, f"{rel}: connections.{cname}", names, out, http)


def _sql_roles(conns):
    return {c["role"] for c in _dict(conns).values()
            if isinstance(c, dict) and c.get("driver") == "sql/postgresql"
            and isinstance(c.get("role"), str)}


def _node_connection_roles(node, sdir, apis):
    """The SQL roles a node's connections name: a scheduler node's
    schedule.yaml, an api node's api.yaml."""
    roles = set()
    if is_scheduler_node(node):
        roles |= _sql_roles(_dict(_seed_yaml(node, sdir, "schedule.yaml")).get("connections"))
    if node.get("name") in apis:
        roles |= _sql_roles(apis[node.get("name")][1].get("connections"))
    return roles


def _check_partner_access(data, nodes, bricks, faults, answer_key, third, apis, sdir, out):
    """Out of reach (master spec 6.3, 10.2; W2 item 1): no third-party node
    in the starter pack, none an expected fix names, the partners' roles
    theirs alone, and a third-party postgres node's pg_hba.conf admitting
    those roles only, on the partners' database."""
    if not third.nodes:
        return
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    for node in nodes:
        if node.get("role") != "bastion":
            continue
        for fname, rel in _dict(node.get("seed_files")).items():
            if is_seed_folder_entry(fname) or not isinstance(rel, str):
                continue
            path = _inside(sdir, rel)
            try:
                text = path.read_text(encoding="utf-8") if path is not None and path.is_file() \
                    else ""
            except (OSError, UnicodeDecodeError):
                continue
            for name in sorted(third.nodes):
                if re.search(rf"(?<![A-Za-z0-9_.-]){re.escape(name)}(?![A-Za-z0-9_-])", text):
                    out.append(f"{rel}: names node {name}, a third party's: the partners' nodes "
                               "are not among the starter pack's nodes (master spec 10.2)")
    issues = [i for i in data.get("issues") or [] if isinstance(i, dict)]
    instances = {i.get("id"): i for i in data.get("fault_instances") or [] if isinstance(i, dict)}
    for entry in _dict(answer_key).get("instances") or []:
        if not isinstance(entry, dict) or entry.get("instance") not in instances:
            continue
        iid = entry["instance"]
        node = instances[iid].get("node")
        if node not in third.nodes:
            continue
        expected = {i.get("expected_resolution") for i in issues if iid in (i.get("covers") or [])}
        if "fix" in expected or "fix" in _dict(entry.get("acceptable")):
            out.append(f"gm/answer-key.yaml: instances[{iid}]: an expected fix on node {node}, a "
                       "third party's: every fix is the customer's (master spec 6.3, 10.2)")
    theirs = {}
    for name in sorted(third.nodes):
        for role in _node_connection_roles(by_name[name], sdir, apis):
            theirs.setdefault(role, name)
    for node in nodes:
        name = node.get("name")
        if name in third.nodes:
            continue
        crontab = node.get("crontab_roles")
        named = _node_connection_roles(node, sdir, apis) | (
            {r for r in crontab if isinstance(r, str)} if isinstance(crontab, list) else set())
        for role in sorted(named & set(theirs)):
            out.append(f"{label}: nodes[{name}]: names role {role}, a third party's (node "
                       f"{theirs[role]}'s connection): the partners' roles are theirs alone "
                       "(master spec 10.2, W2 item 1)")
    for name in sorted(third.nodes):
        brick = bricks.get(name)
        if brick is None or brick.id != POSTGRES_BRICK:
            continue
        rel, lines = _hba_text_lines(by_name[name], sdir)
        if lines is None:
            continue
        for number, f in lines:
            if tuple(f) in GM_HBA_LINES or f[-1] == "reject":
                continue
            if f[0].startswith("host") and len(f) >= 3 and "gm_check" in f[2].split(","):
                out.append(f"{rel}: line {number}: {' '.join(f)}: a third party's database "
                           "admits gm_check over its own socket only (its local line), never "
                           "from the network: no host line names gm_check (spec D383, access "
                           "model 8)")
                continue
            roles = f[2].split(",") if len(f) == 5 else []
            if len(f) == 5 and f[0] == "host" and f[1] == PARTNERS_DATABASE \
                    and f[4] == "scram-sha-256" and roles and all(r in theirs for r in roles):
                continue
            out.append(f"{rel}: line {number}: {' '.join(f)}: a third party's database admits "
                       f"no role but the partners' own ({', '.join(sorted(theirs)) or 'none'}) on "
                       f"{PARTNERS_DATABASE} (host {PARTNERS_DATABASE} <roles> <address> "
                       "scram-sha-256); every other line is the GM's or a reject (master spec "
                       "10.2, W2 item 1)")
        if not lines or tuple(lines[-1][1]) != CLOSING_HBA:
            out.append(f"{rel}: its last line is not {' '.join(CLOSING_HBA)} (a third party's "
                       "database; W2 item 1)")


def _check_vaults(nodes, bricks, http, out):
    """postgres' vault_target and vault_credential (W1 item 6, W1-x): checked
    as an http connection's target and credential."""
    for node in nodes:
        brick = bricks.get(node.get("name"))
        if brick is None or brick.id != POSTGRES_BRICK:
            continue
        params = _dict(node.get("parameters"))
        p = f"scenario.yaml: nodes[{node.get('name')}].parameters"
        if params.get("vault_target") is not None:
            problem = _http_target_problem(params["vault_target"], http)
            if problem:
                out.append(f"{p}.vault_target: {problem}")
        if params.get("vault_credential") is not None:
            problem = _credential_problem(params["vault_credential"])
            if problem:
                out.append(f"{p}.vault_credential: {problem}")


def handed_over_credentials(data):
    """The partners' credentials handed over with partners.md (spec D365,
    D433; W4 item 1): every name a third_parties: entry lists under
    `credentials:`, in order, once; [] when none."""
    names = []
    entries = data.get("third_parties") if isinstance(data, dict) else None
    for entry in entries if isinstance(entries, list) else []:
        creds = _dict(entry).get("credentials")
        for name in creds if isinstance(creds, list) else []:
            if isinstance(name, str) and name not in names:
                names.append(name)
    return names


def partners_placeholders(text):
    """{name: first line} of the `{{credential:<name>}}` placeholders of a
    partners.md (W4 item 1), in their order."""
    found = {}
    for number, line in enumerate(text.splitlines(), 1):
        for m in CREDENTIAL_PLACEHOLDER_RE.finditer(line):
            found.setdefault(m.group(1), number)
    return found


def _check_handed_credentials(data, nodes, apis, sdir, out):
    """A third_parties: entry's `credentials:` (access model 3 and 6, master
    spec 10.2; spec D365, D433; W4 item 1): the customer's own HTTP
    credentials with that partner, handed over with partners.md. Each a
    credential's name, listed once, accepted by an endpoint answering under
    the entry's hostname, never partners_backend nor a node's
    vault_credential; the bastion's partners.md names each as
    {{credential:<name>}} and names no other."""
    label = "scenario.yaml"
    entries = data.get("third_parties")
    entries = [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []
    vaults = {}
    for node in nodes:
        value = _dict(node.get("parameters")).get("vault_credential")
        if isinstance(value, str):
            vaults.setdefault(value, node.get("name"))
    endpoints = [e for _, (_, content) in sorted(apis.items())
                 for e in _dict(_dict(content).get("endpoints")).values() if isinstance(e, dict)]
    listed = {}
    for i, entry in enumerate(entries):
        if "credentials" not in entry:
            continue
        tid = entry.get("id", i)
        p = f"{label}: third_parties[{tid}].credentials"
        creds = entry["credentials"]
        if not (isinstance(creds, list) and creds):
            out.append(f"{p}: not a non-empty list of credential names (absent: none handed "
                       "over)")
            continue
        host = entry.get("hostname")
        for name in creds:
            problem = _credential_problem(name)
            if problem:
                out.append(f"{p}: {problem}")
                continue
            if name in listed:
                out.append(f"{p}: {name} is listed by third_parties[{listed[name]}] too")
                continue
            listed[name] = tid
            if name == PARTNERS_BACKEND_CREDENTIAL:
                out.append(f"{p}: {name} is the partners' back end's own credential, never the "
                           "customer's: it is never handed over (spec D365; W4 item 1)")
                continue
            if name in vaults:
                out.append(f"{p}: {name} is node {vaults[name]}'s vault_credential, the "
                           "customer's archiving key, which no player is handed (spec D365; W4 "
                           "item 1)")
                continue
            if not any(host in (e.get("hosts") or []) and name in (e.get("credentials") or [])
                       for e in endpoints
                       if isinstance(e.get("hosts"), list)
                       and isinstance(e.get("credentials"), list)):
                out.append(f"{p}: {name}: no endpoint answering under {host} accepts it "
                           "(api.yaml credentials:): a credential handed over is one the "
                           "partner checks (spec D365; W4 item 1)")
    rel, path = None, None
    for node in nodes:
        if node.get("role") == "bastion" and PARTNERS_SEED_FILE in _dict(node.get("seed_files")):
            rel, path = _seed_path(node, sdir, PARTNERS_SEED_FILE)
    used = {}
    if path is not None:
        try:
            used = partners_placeholders(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            out.append(f"{rel}: unreadable ({exc})")
    for name, number in used.items():
        if name not in listed:
            out.append(f"{rel}:{number}: {{{{credential:{name}}}}} names a credential no "
                       "third_parties: entry lists (credentials:; W4 item 1)")
    for name, tid in listed.items():
        if name not in used:
            where = rel or "the bastion maps no partners.md"
            out.append(f"{label}: third_parties[{tid}].credentials: {name} is not named in "
                       f"partners.md ({where}) as {{{{credential:{name}}}}}: a credential is "
                       "handed over with partners.md (spec D365; W4 item 1)")


def _domain_entry_locations(entry):
    """(database, node/database) of a domains: entry's at:."""
    at = _dict(entry).get("at")
    if isinstance(at, str):
        return [(None, at)]
    return [(db, loc) for db, loc in at.items() if isinstance(loc, str)] \
        if isinstance(at, dict) else []


def _check_domain_engines(data, bricks, catalog_root, out):
    """A domain's engines: range (master spec 5.4, spec D772): every node a
    domains: entry places it on runs an engine inside it."""
    label = "scenario.yaml"
    entries = data.get("domains")
    for i, entry in enumerate(entries if isinstance(entries, list) else []):
        did = _dict(entry).get("id")
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        path = Path(catalog_root) / "domains" / did / "domain.yaml"
        try:
            domain = strict_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue                         # reported by the domain's own check
        spec = _dict(domain).get("engines")
        if spec is None or engine_range_problem(spec) is not None:
            continue
        for database, location in _domain_entry_locations(entry):
            node = location.partition("/")[0]
            brick = bricks.get(node)
            if brick is not None and not engine_in_range(brick.engine, spec):
                where = "at" if database is None else f"at.{database}"
                out.append(f"{label}: domains[{_item_label(entry, i)}].{where}: {location}: "
                           f"{node} runs engine {brick.engine}, outside domain {did}'s engines "
                           f"({spec}; master spec 5.4)")


def _partner_data_files(domain_dir):
    """A domain's partner state files, producers/partners/<prefix>/data.sql
    (W2 items 1 and 3); public/<name>/ holds none (spec D369)."""
    base = domain_dir / "producers" / "partners"
    return sorted(p for p in base.glob("*/data.sql") if p.is_file()) if base.is_dir() else []


def node_creates(sdir, data, node, catalog_root=REPO_ROOT):
    """The DataFileCreates of what is created on a postgres node (W2 item 1,
    spec D360): its data file's (node_data_file_creates), plus, for every
    domains: entry placed there, each at: database and the roles and
    databases its schema and load files create, plus, on the partners'
    node (the postgres node the third_parties: entries list), each composed
    domain's partner data.sql, plus each purposes: entry's ddl: file whose
    part the scenario maps to this node (v0.5 chunk 29b, capture W3
    addendum item 6 (e)). None when nothing creates anything there.
    Read by the location, crontab-role and governance checks, by
    localimpl.data_login_roles and inject.password_plan."""
    sdir = Path(sdir)
    nodes = [n for n in _dict(data).get("nodes") or [] if isinstance(n, dict)]
    name = node.get("name") if isinstance(node, dict) else node
    node = next((n for n in nodes if n.get("name") == name), node if isinstance(node, dict) else {})
    own = node_data_file_creates(sdir, node)
    created = DataFileCreates(own.file if own else f"domains on node {name}", set(), set(),
                              False, [], [])
    if own is not None:
        created.databases |= own.databases
        created.roles |= own.roles
        created.pg_cron = own.pg_cron
        created.logins += own.logins
        created.sources.append(own.file)

    def take(path, rel):
        try:
            found = data_file_creates(path.read_text(encoding="utf-8"), rel)
        except (OSError, UnicodeDecodeError):
            return
        created.databases |= found.databases
        created.roles |= found.roles
        created.logins += [r for r in found.logins if r not in created.logins]
        created.sources.append(rel)

    entries = _dict(data).get("domains")
    entries = [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []
    for entry in entries:
        did = entry.get("id")
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        domain_dir = Path(catalog_root) / "domains" / did
        try:
            domain = _dict(yaml.safe_load((domain_dir / "domain.yaml").read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue
        for database, location in _domain_entry_locations(entry):
            lnode, sep, ldb = location.partition("/")
            if lnode != name or not sep:
                continue
            created.databases.add(ldb)
            if database is None:
                files = [domain.get("schema"), domain.get("load")]
            else:
                files = [f"data/{database}/schema.sql", f"data/{database}/load.sql"]
            for rel in files:
                path = _inside(domain_dir, rel) if isinstance(rel, str) else None
                if path is not None and path.is_file():
                    take(path, f"domains/{did}/{rel}")
    third = _dict(data).get("third_parties")
    listed = {n for e in third if isinstance(e, dict) for n in e.get("nodes") or []
              if isinstance(n, str)} if isinstance(third, list) else set()
    brick = _dict(node.get("brick")).get("id")
    if name in listed and brick == POSTGRES_BRICK:
        for entry in entries:
            did = entry.get("id")
            if isinstance(did, str) and PURPOSE_ID_RE.match(did):
                domain_dir = Path(catalog_root) / "domains" / did
                for path in _partner_data_files(domain_dir):
                    take(path, f"domains/{did}/{path.relative_to(domain_dir)}")
    purposes = _dict(data).get("purposes")
    for entry in purposes if isinstance(purposes, list) else []:
        pid = _dict(entry).get("id")
        if not (isinstance(pid, str) and PURPOSE_ID_RE.match(pid)):
            continue
        purpose_dir = Path(catalog_root) / "purposes" / pid
        try:
            purpose = _dict(yaml.safe_load((purpose_dir / "purpose.yaml")
                                           .read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue
        mapped = _dict(_dict(entry).get("parts"))
        for part, rel in purpose_ddl(purpose):
            location = mapped.get(part)
            if not (isinstance(location, str) and location.partition("/")[0] == name):
                continue
            path = _inside(purpose_dir, rel)
            if path is not None and path.is_file():
                take(path, f"purposes/{pid}/{rel}")    # W3 addendum, item 6 (e)
    if not created.sources:
        return None
    return created


def _check_domains_v05(data, nodes, third, sdir, catalog_root, out):
    """No domain's at: on a standby; a composed domain with a partner
    data.sql needs a partners' postgres node (W2 item 1), unless
    composition.yaml leaves that partner's folder out (chunk 29's (b)); a
    composed domain shipping data/cron.sql sits on one node, which preloads
    pg_cron and whose data file creates it (chunk 29's (d))."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    left_out = left_out_of(_composition_content(sdir))
    entries = data.get("domains")
    for i, entry in enumerate(entries if isinstance(entries, list) else []):
        if not isinstance(entry, dict):
            continue
        p = f"{label}: domains[{_item_label(entry, i)}]"
        for database, location in _domain_entry_locations(entry):
            lnode = location.partition("/")[0]
            if _dict(by_name.get(lnode)).get("standby_of") is not None:
                where = "at" if database is None else f"at.{database}"
                out.append(f"{p}.{where}: {location}: {lnode} is a standby (standby_of "
                           f"{by_name[lnode]['standby_of']}): a standby is no location (W2 "
                           "item 1)")
        did = entry.get("id")
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        domain_dir = Path(catalog_root) / "domains" / did
        if third.db_node is None:
            for path in _partner_data_files(domain_dir):
                if (did, path.parent.relative_to(domain_dir / "producers").as_posix()) \
                        in left_out:
                    continue                 # left out: skipped with no partners' database
                out.append(f"{p}: domains/{did}/{path.relative_to(domain_dir)} plants a "
                           "partner's state, but no third_parties: entry lists a postgres node "
                           f"(the partners' database, {PARTNERS_DATABASE}; W2 items 0 and 1)")
        if (domain_dir / CRON_FILE).is_file():
            _check_domain_cron(entry, did, by_name, sdir, p, out, domain_dir)


def _composition_content(sdir):
    """composition.yaml's content beside scenario.yaml, or None."""
    path = Path(sdir) / "composition.yaml" if sdir is not None else None
    if path is None or not path.is_file():
        return None
    try:
        return strict_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None                          # reported by check_composition


def _check_domain_cron(entry, did, by_name, sdir, p, out, domain_dir=None):
    """A composed domain's data/cron.sql runs on its node, in its
    cron.database_name (chunk 29's (d), spec D405): every location of the
    domain on one node, whose seed postgresql.conf preloads pg_cron and whose
    data file creates the extension; every job in a database the entry's
    at: places there (W4 item 2: the file is read from the catalogue, never
    renamed)."""
    shown = f"domains/{did}/{CRON_FILE}"
    nodes = []
    for _, location in _domain_entry_locations(entry):
        lnode = location.partition("/")[0]
        if lnode not in nodes:
            nodes.append(lnode)
    if len(nodes) != 1:
        out.append(f"{p}: {shown} schedules pg_cron jobs on the domain's node, but its at: "
                   f"names {len(nodes)} nodes ({', '.join(nodes) or 'none'}); a domain shipping "
                   "one sits on one node")
        return
    placed = [loc.partition("/")[2] for _, loc in _domain_entry_locations(entry)]
    try:
        text = (domain_dir / CRON_FILE).read_text(encoding="utf-8") if domain_dir else ""
    except (OSError, UnicodeDecodeError):
        text = ""                            # reported by check_domain_dir
    for number, job, database, _ in cron_jobs(text):
        if database is not None and database not in placed:
            out.append(f"{p}: {shown}:{number}: job {job} runs in database {database}, which "
                       f"this entry's at: does not place on {nodes[0]} (it places "
                       f"{', '.join(placed)}): a cron.sql is read from the catalogue and names "
                       "its jobs' databases as written, so at: must name them so")
    node = by_name.get(nodes[0])
    if node is None or node.get("role") != "database":
        return                               # reported with the at:
    preloaded, _, rel = node_pg_cron(node, sdir)
    if not preloaded:
        where = f"its seed postgresql.conf ({rel})" if rel else "it seeds no postgresql.conf"
        out.append(f"{p}: {shown} schedules pg_cron jobs on node {nodes[0]}, which does not "
                   f"preload pg_cron ({where}; shared_preload_libraries, master spec 7.2)")
        return
    created = node_data_file_creates(sdir, node)
    if created is None or not created.pg_cron:
        out.append(f"{p}: {shown} schedules pg_cron jobs on node {nodes[0]}, whose data file "
                   "does not create the extension pg_cron (CREATE EXTENSION pg_cron, in "
                   "cron.database_name)")


# --- v0.5: the loader's support for the parts (build plan chunk 29; capture W3
# --- items 0 and 6 of specs/versions/v0.5/wave-log.md; spec D401, D405) ---

KEYS_FILE = "data/keys.sql"         # a core's key functions; a part's (chunk 29's (a))
CRON_FILE = "data/cron.sql"         # a domain's pg_cron jobs (chunk 29's (d))
LEFT_OUT_KEYS = ("domain", "producer", "reason")
_PRODUCER_RE = re.compile(r"^(?:(api|partners|public)/)?([a-z][a-z0-9-]*)$")
_KEY_FUNCTION_RE = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+pg_temp\.([a-z][a-z0-9]*)_[a-z0-9_]*\s*\(",
    re.IGNORECASE)
_KEY_ANY_FUNCTION_RE = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+pg_temp\.([a-z][a-z0-9]*)_", re.IGNORECASE)
_CREATE_LINE_RE = re.compile(r"^\s*CREATE\b", re.IGNORECASE)
_CRON_CALL_RE = re.compile(r"^SELECT\s+cron\s*\.\s*schedule_in_database\s*\(", re.IGNORECASE)


def left_out_of(content):
    """{(domain, producer)} of a composition record's left_out: (chunk 29's
    (b)), its well-formed entries only (check_composition reports the rest)."""
    entries = _dict(content).get("left_out")
    return {(e.get("domain"), e.get("producer")) for e in entries
            if isinstance(e, dict) and isinstance(e.get("domain"), str)
            and isinstance(e.get("producer"), str)} if isinstance(entries, list) else set()


def check_left_out(content, found, catalog_root, rel, out):
    """composition.yaml's optional left_out: (capture W3 item 0, chunk 29's
    (b)): a list of {domain, producer, reason}, each `producer` a folder
    under a composed domain's producers/ (`pms`, `api/clinic-api`,
    `partners/xlab`), once."""
    entries = content.get("left_out")
    if "left_out" not in content:
        return
    if not isinstance(entries, list) or not entries:
        out.append(f"{rel}: left_out: {entries!r} is not a non-empty list of {{domain, "
                   "producer, reason}}")
        return
    seen = []
    for i, entry in enumerate(entries):
        p = f"{rel}: left_out[{i}]"
        if not isinstance(entry, dict):
            out.append(f"{p}: not a mapping {{domain, producer, reason}}")
            continue
        _unknown_keys(entry, LEFT_OUT_KEYS, p, "a left_out entry", out)
        for key in LEFT_OUT_KEYS:
            if not (isinstance(entry.get(key), str) and entry[key].strip()):
                out.append(f"{p}.{key}: missing or empty")
        did, producer = entry.get("domain"), entry.get("producer")
        if not (isinstance(did, str) and isinstance(producer, str)):
            continue
        if did not in found:
            out.append(f"{p}.domain: {did} is not a domain of domains:")
            continue
        if (did, producer) in seen:
            out.append(f"{p}: {did} {producer} left out twice")
        seen.append((did, producer))
        m = _PRODUCER_RE.match(producer)
        if m is None or (m.group(1) is None and m.group(2) in RESERVED_PRODUCER_FOLDERS):
            out.append(f"{p}.producer: {producer!r} is not a producer folder (<node>, "
                       "api/<node>, partners/<prefix> or public/<name>)")
            continue
        folder = _dict(found[did][1]).get("producers")
        base = Path(catalog_root) / "domains" / did
        path = _inside(base, folder) if isinstance(folder, str) else None
        if path is None or not (path / producer).is_dir():
            out.append(f"{p}.producer: {producer}: not a folder of domains/{did}/"
                       f"{(folder or 'producers/').rstrip('/')}/ (a producer folder of the "
                       "composed domain)")


def _check_part_sql(domain_dir, data, base, out):
    """A part's data/keys.sql (check_part_keys) and any domain's
    data/cron.sql (check_cron_file), when present (chunk 29's (a), (d))."""
    for rel, check in ((KEYS_FILE, "keys"), (CRON_FILE, "cron")):
        path = domain_dir / rel
        if not path.is_file() or (check == "keys" and "requires" not in data):
            continue                         # a core's keys.sql: formats.md, unchecked
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            out.append(f"{_rel(path, base)}: cannot be read: {exc}")
            continue
        if check == "cron":
            out.extend(check_cron_file(text, _rel(path, base)))
            continue
        requires = data.get("requires")
        core = requires[0] if isinstance(requires, list) and requires else None
        core_keys = domain_dir.parent / str(core) / KEYS_FILE
        try:
            core_text = core_keys.read_text(encoding="utf-8") if core_keys.is_file() else ""
        except (OSError, UnicodeDecodeError):
            core_text = ""
        out.extend(check_part_keys(text, _rel(path, base), core_text))


def _key_prefixes(text):
    return {m.group(1).lower() for m in map(_KEY_ANY_FUNCTION_RE.match, text.splitlines()) if m}


def check_part_keys(text, rel, core_text=None):
    """Problems of a part's data/keys.sql (capture W3 item 0, chunk 29's
    (a)): every CREATE at the start of a line a `CREATE [OR REPLACE] FUNCTION
    pg_temp.<prefix>_<name>(`, one prefix throughout, its own: never `core`
    nor a prefix of the core's keys.sql (`core_text`), streamed in the same
    session after it."""
    out, prefixes = [], []
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("--") or not _CREATE_LINE_RE.match(line):
            continue
        m = _KEY_FUNCTION_RE.match(line)
        if m is None:
            out.append(f"{rel}:{number}: {line.strip()[:80]}: a part's keys.sql creates "
                       "pg_temp.<its prefix>_* functions only")
            continue
        prefix = m.group(1).lower()
        if prefix not in prefixes:
            prefixes.append(prefix)
    if len(prefixes) > 1:
        out.append(f"{rel}: functions under {len(prefixes)} prefixes ({', '.join(prefixes)}): "
                   "a part's keys share its one prefix (pg_temp.<prefix>_*)")
    core = _key_prefixes(core_text or "") | {"core"}
    for prefix in prefixes:
        if prefix in core:
            out.append(f"{rel}: pg_temp.{prefix}_*: the core's prefix; a part's keys take its "
                       "own (lab_, portal_), streamed after the core's in one session")
    return out


def _split_arguments(text):
    """A call's arguments, split at the top-level commas outside quotes and
    parentheses (dollar-quoted bodies already blanked by sql_statements)."""
    args, depth, buf, i = [], 0, [], 0
    while i < len(text):
        c = text[i]
        if c == "'":
            j = i + 1
            while j < len(text):
                if text.startswith("''", j):
                    j += 2
                    continue
                if text[j] == "'":
                    break
                j += 1
            buf.append(text[i:j + 1])
            i = j + 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == "," and depth == 0:
            args.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    if "".join(buf).strip():
        args.append("".join(buf).strip())
    return args


_NAMED_ARGUMENT_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:=>|:=)\s*(.*)$", re.DOTALL)
_SINGLE_QUOTED_RE = re.compile(r"^'((?:[^']|'')*)'$", re.DOTALL)


def cron_jobs(text):
    """[(line, job, database, written)] of a cron.sql's
    `cron.schedule_in_database(...)` calls (W4 item 2): the job's name and
    its database as single-quoted literals (None when not one), `written`
    the database argument as written (None when absent); the database is
    the fourth positional argument or the one named `database` (`=>` or
    `:=`)."""
    jobs = []
    for number, stmt in sql_statements(text):
        m = _CRON_CALL_RE.match(stmt.strip())
        if not m:
            continue
        body = stmt.strip()[m.end():]
        body = body[:body.rfind(")")] if ")" in body else body
        positional, named = [], {}
        for arg in _split_arguments(body):
            nm = _NAMED_ARGUMENT_RE.match(arg)
            if nm:
                named[nm.group(1).lower()] = nm.group(2).strip()
            else:
                positional.append(arg)
        written = named.get("database", positional[3] if len(positional) > 3 else None)
        name = named.get("job_name", positional[0] if positional else None)

        def literal(value):
            lm = _SINGLE_QUOTED_RE.match(value) if isinstance(value, str) else None
            return lm.group(1).replace("''", "'") if lm else None
        jobs.append((number, literal(name), literal(written), written))
    return jobs


def check_cron_file(text, rel):
    """Problems of a domain's data/cron.sql (capture W3 item 6 (d), spec
    D405): `SELECT cron.schedule_in_database(...)` calls only, at least one,
    each naming its database as a single-quoted literal (W4 item 2: the
    loader checks it against the entry's at:)."""
    out = []
    statements = sql_statements(text)
    for number, stmt in statements:
        if not _CRON_CALL_RE.match(stmt.strip()):
            out.append(f"{rel}:{number}: {' '.join(stmt.split())[:80]}: a cron.sql holds "
                       "SELECT cron.schedule_in_database(...) calls only")
    for number, job, database, written in cron_jobs(text):
        if database is None:
            what = f"its database {written}" if written else "no database (the fourth argument)"
            out.append(f"{rel}:{number}: job {job or '?'}: {what} is not a single-quoted "
                       "literal: a cron.sql names its jobs' databases as written, which the "
                       "loader checks against the domain's at: (W4 item 2)")
    if not statements:
        out.append(f"{rel}: schedules no job (SELECT cron.schedule_in_database(...))")
    return out


def node_pg_cron(node, sdir):
    """(preloaded, cron.database_name, the seed's path) of a postgres node,
    read from its seed postgresql.conf: whether shared_preload_libraries
    names pg_cron, and the database pg_cron keeps its jobs in (`postgres`,
    pg_cron's default, when unset)."""
    rel, path = _seed_path(_dict(node), Path(sdir), POSTGRESQL_CONF)
    if path is None:
        return False, None, rel
    try:
        settings = read_conf_settings(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False, None, rel
    preload = [lib.strip() for lib in
               _conf_text_value(settings.get("shared_preload_libraries")).split(",")]
    database = _conf_text_value(settings.get("cron.database_name")) or "postgres"
    return "pg_cron" in preload, database, rel


def _check_v05(data, nodes, bricks, faults, answer_key, third, apis, http, sdir, catalog_root,
               out):
    """v0.5's scenario checks beyond the node's own (build plan chunk 6)."""
    _check_standbys(nodes, bricks, sdir, out)
    _check_monitors(data, nodes, bricks, faults, third, sdir, out)
    _check_fault_instance_options(data, nodes, bricks, faults, out)
    _check_api_nodes(nodes, bricks, third, apis, http, sdir, out)
    _check_partner_access(data, nodes, bricks, faults, answer_key, third, apis, sdir, out)
    _check_vaults(nodes, bricks, http, out)
    _check_handed_credentials(data, nodes, apis, sdir, out)
    _check_domains_v05(data, nodes, third, sdir, catalog_root, out)
    _check_data_register(data, nodes, answer_key, sdir, catalog_root, out)


# --- v0.5: purposes and domains (build plan chunk 6b; master spec 6.6, 12.1, 15;
# --- formats.md "Purpose definition"; W2 item 1; spec D354, D360) ---

PARTNER_DATA_FILE = "data.sql"      # a partner folder's state (W2 item 1)
THIRD_PARTY_PARTS = ("receiver", "partner")   # a declared third party's node (v0.5)
HTTP_PARTS = ("api", "partner", "receiver")   # an HTTP connection is named for the part it reaches
# v0.5 chunk 33 (spec D438): a part reached under several hostnames has one
# HTTP connection per hostname, <part>_<w> (partner_central), checked as its part.
HTTP_CONNECTION_RE = re.compile(rf"^({'|'.join(HTTP_PARTS)})(_[a-z][a-z0-9]*)?$")
INVARIANT_JUDGED = ("runs", "triggers", "end-to-end", "code", "definition")
ROUND_TRIP_ASKERS = ("customer", "partner")
OPS_SCHEMA = "ops"                  # a purpose's own tables in a domain's database (12.1)
_ROUTINE_RE = re.compile(r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(FUNCTION|PROCEDURE)\s+([^\s(]+)",
                         re.IGNORECASE)
_SECURITY_DEFINER_RE = re.compile(r"\bSECURITY\s+DEFINER\b", re.IGNORECASE)
_SEARCH_PATH_RE = re.compile(
    r"\bSET\s+search_path\s*(?:=|\bTO\b)\s*(.*?)(?=\s+(?:AS|LANGUAGE|SECURITY|SET|IMMUTABLE|"
    r"STABLE|VOLATILE|STRICT|CALLED|RETURNS|COST|ROWS|PARALLEL|LEAKPROOF|NOT|EXTERNAL|SUPPORT|"
    r"TRANSFORM|WINDOW|BEGIN|RETURN)\b|\s*$)", re.IGNORECASE | re.DOTALL)
_DOLLAR_TAG_RE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)?\$")


def _v05_shaped(data):
    """A scenario with third_parties: or domains: (W2 item 1: the receiver rule)."""
    return "third_parties" in data or "domains" in data


def _third_party_nodes(data):
    entries = data.get("third_parties")
    return {n for e in entries if isinstance(e, dict) for n in e.get("nodes") or []
            if isinstance(n, str)} if isinstance(entries, list) else set()


def third_party_nodes(data, sdir=None, catalog_root=REPO_ROOT):
    """Every node the loader counts as a third party's (master spec 10.2):
    each third_parties: entry's nodes, and the partners' shared nodes found
    by name when they serve the owners alone (owners_alone_nodes, spec
    D421; `sdir` for composition.yaml's left_out:). The one source of the
    customer's governance leaving them out (spec D469): no governance:
    location or outbox there, no governance walk of one."""
    data = _dict(data)
    nodes = _third_party_nodes(data)
    owners = owners_alone_nodes(data, left_out_of(_composition_content(sdir)), catalog_root)
    if owners is not None:
        nodes |= {n for n in (owners.scheduler, owners.api) if n is not None}
    return nodes


def sql_statements(text):
    """(line, statement) of each statement of a SQL file, comments and
    dollar-quoted bodies blanked (their newlines kept), single-quoted
    literals kept; split at each `;` outside them. A backslash outside
    them (a psql meta-command) ends the statement before it and the
    meta-command, up to the end of its line, is a statement of its own.
    No SQL parser."""
    out, buf, line, start = [], [], 1, 1
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "-" and text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            buf.append(" ")
            i = j
            continue
        if c == "/" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            chunk = text[i:j]
            buf.append("\n" * chunk.count("\n") or " ")
            line += chunk.count("\n")
            i = j
            continue
        if c == "'":
            j = i + 1
            while j < n:
                if text[j] == "'" and text.startswith("''", j):
                    j += 2
                    continue
                if text[j] == "'":
                    break
                j += 1
            chunk = text[i:j + 1]
            buf.append(chunk)
            line += chunk.count("\n")
            i = j + 1
            continue
        if c == "$":
            m = _DOLLAR_TAG_RE.match(text, i)
            if m:
                end = text.find(m.group(0), m.end())
                end = n if end < 0 else end + len(m.group(0))
                chunk = text[i:end]
                buf.append(" $body$ " + "\n" * chunk.count("\n"))
                line += chunk.count("\n")
                i = end
                continue
        if c == "\\":
            statement = "".join(buf)
            if statement.strip():
                out.append((start, statement))
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append((line, text[i:j]))
            buf = []
            i = j
            start = line
            continue
        if c == ";":
            statement = "".join(buf)
            if statement.strip():
                out.append((start, statement))
            buf = []
            i += 1
            start = line
            continue
        if c == "\n":
            line += 1
            if not "".join(buf).strip():
                start = line
        buf.append(c)
        i += 1
    if "".join(buf).strip():
        out.append((start, "".join(buf)))
    return out


def _check_security_definer(path, rel, out):
    """Every CREATE [OR REPLACE] FUNCTION|PROCEDURE holding SECURITY DEFINER
    holds SET search_path = <a fixed path>, never naming "$user" (master
    spec 6.1, 15; W2 item 1)."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        out.append(f"{rel}: cannot be read: {exc}")
        return
    for number, statement in sql_statements(text):
        m = _ROUTINE_RE.match(statement)
        if m is None or not _SECURITY_DEFINER_RE.search(statement):
            continue
        what = f"{rel}: line {number}: {m.group(1).upper()} {m.group(2)}"
        path_set = _SEARCH_PATH_RE.search(statement)
        if path_set is None:
            out.append(f"{what}: SECURITY DEFINER without SET search_path = <a fixed path> "
                       "(master spec 6.1, 15)")
        elif "$user" in path_set.group(1).lower():
            out.append(f"{what}: SECURITY DEFINER with a search_path naming \"$user\": a fixed "
                       "path names schemas only (master spec 6.1, 15)")


def _domain_sql_files(domain_dir, data):
    """The SQL files a domain's SECURITY DEFINER check reads (W2 item 1): its
    schema and load files, data/derive.sql, data/keys.sql, and each partner
    folder's data.sql."""
    files = [path for _, path in _domain_schema_files(domain_dir, data)]
    databases = data.get("databases")
    if isinstance(databases, list):
        files += [domain_dir / "data" / db / "load.sql" for db in databases
                  if isinstance(db, str) and SQL_NAME_RE.match(db)]
    elif isinstance(data.get("load"), str):
        load = _inside(domain_dir, data["load"])
        files += [load] if load is not None else []
    files += [domain_dir / "data" / "derive.sql", domain_dir / "data" / "keys.sql"]
    files += _partner_data_files(domain_dir)
    seen = []
    for path in files:
        if path is not None and path.is_file() and path not in seen:
            seen.append(path)
    return seen


def _module_sql_problems(path, rel, out):
    """A module material SQL file: the pinned path of its SECURITY DEFINER
    routines, and no role or database created (capture W1 §1.3; master spec
    5.2)."""
    _check_security_definer(path, rel, out)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return                               # reported by the pinned-path check
    for number, line in enumerate(lines, 1):
        if _CREATE_NAME_RE.match(line):
            out.append(f"{rel}:{number}: the module material creates no role or database "
                       "(master spec 5.2); its grants go to the domain's roles")


def _module_material_mapping(data, label, out):
    """`module_material:` as a mapping of known keys (capture W1 §1.3), or {}."""
    material = data.get("module_material")
    if material is None:
        return {}
    if not isinstance(material, dict):
        out.append(f"{label}: module_material: not a mapping ({', '.join(MODULE_OPTIONS)} -> "
                   "its files)")
        return {}
    for key in material:
        if key not in MODULE_OPTIONS:
            out.append(f"{label}: module_material.{key}: not a module "
                       f"({', '.join(MODULE_OPTIONS)})")
    return {k: v for k, v in material.items() if k in MODULE_OPTIONS}


def _module_file(root, rel, suffix, what, base, label, out):
    """A module material file: a path inside `root` ending in `suffix`, existing;
    its Path, or None (reported)."""
    path = _inside(root, rel) if isinstance(rel, str) else None
    if path is None or path.suffix != suffix:
        out.append(f"{label}: {what}: {rel!r} is not a path inside the folder ending in {suffix}")
    elif not path.is_file():
        out.append(f"{_rel(root / rel, base)}: missing file ({label} {what})")
    else:
        return path
    return None


def _check_domain_module_material(domain_dir, data, base, label, out):
    """A domain's `module_material:` (capture W1 §1.3; master spec 6.2): one .sql
    file per module, none on a domain with databases:."""
    for key, rel in _module_material_mapping(data, label, out).items():
        what = f"module_material.{key}"
        if "databases" in data:
            out.append(f"{label}: module_material: a domain with databases: has no module "
                       "material yet; one file runs in one database")
            break
        path = _module_file(domain_dir, rel, ".sql", what, base, label, out)
        if path is not None:
            _module_sql_problems(path, _rel(path, base), out)


def _check_purpose_module_material(purpose_dir, data, parts, base, label, out):
    """A purpose's `module_material:` (capture W1 §1.3; master spec 6.2): per part,
    a database part's .sql or a runner part's .yaml holding only jobs: and
    queries:; read only, the GM copies it."""
    for key, by_part in _module_material_mapping(data, label, out).items():
        if not isinstance(by_part, dict) or not by_part:
            out.append(f"{label}: module_material.{key}: not a mapping of parts to files")
            continue
        for part, rel in by_part.items():
            what = f"module_material.{key}.{part}"
            database, runner = is_database_part(part), is_runner_part(part)
            if part not in parts or not (database or runner):
                out.append(f"{label}: {what}: not a database or runner part of the purpose")
                continue
            path = _module_file(purpose_dir, rel, ".sql" if database else ".yaml", what, base,
                                label, out)
            if path is None:
                continue
            if database:
                _module_sql_problems(path, _rel(path, base), out)
            else:
                _check_module_runner_file(path, _rel(path, base), out)


def _check_module_runner_file(path, rel, out):
    """A runner part's module file: a mapping holding only jobs: (a list of
    mappings) and queries: (a mapping), at least one."""
    content = _load_yaml(path, rel, out)
    if content is None:
        return
    if not isinstance(content, dict) or not content \
            or any(k not in ("jobs", "queries") for k in content):
        out.append(f"{rel}: top level: not a mapping holding only jobs: and queries: "
                   "(at least one)")
        return
    jobs, queries = content.get("jobs"), content.get("queries")
    if "jobs" in content and not (isinstance(jobs, list)
                                  and all(isinstance(j, dict) for j in jobs)):
        out.append(f"{rel}: jobs: not a list of jobs")
    if "queries" in content and not isinstance(queries, dict):
        out.append(f"{rel}: queries: not a mapping of queries")


def http_part(name):
    """The part an HTTP connection of a purpose's job reaches: api, partner or
    receiver, for its bare name or a <part>_<w> (partner for partner_central;
    spec D438); None for any other name, a database connection."""
    m = HTTP_CONNECTION_RE.match(name) if isinstance(name, str) else None
    return m.group(1) if m else None


def _check_purpose_v05(purpose_dir, data, label, base, parts, jobs, out):
    """The purpose format's v0.5 extensions (master spec 6.6, 12.1;
    formats.md "Purpose definition"): the round trip, judged:, HTTP
    connections, periodic jobs and their history, endpoint material, the
    purpose's classification:."""
    names = [j.get("name") for j in jobs]
    kind = data.get("kind")
    trips = data.get("round_trips")
    if kind == "round-trip" and "round_trips" not in data:
        out.append(f"{label}: round_trips: missing (a round-trip purpose: one entry per exchange "
                   "it carries; master spec 12.1)")
    elif "round_trips" in data and kind != "round-trip":
        out.append(f"{label}: round_trips: only on a round-trip purpose (kind {kind})")
    if "round_trips" in data and not (isinstance(trips, list) and trips):
        out.append(f"{label}: round_trips: not a non-empty list of exchanges")
    trips = [t for t in trips if isinstance(t, dict)] if isinstance(trips, list) else []
    for i, trip in enumerate(trips):
        p = f"{label}: round_trips[{i}]"
        asks = trip.get("asks")
        if "asks" in trip and asks not in ROUND_TRIP_ASKERS:
            out.append(f"{p}.asks: {asks!r} is not {' or '.join(ROUND_TRIP_ASKERS)}")
        job = _dict(trip.get("request")).get("job")
        if asks == "customer" and job is not None and job not in names:
            out.append(f"{p}.request.job: {job} is not a job of the purpose (the customer asks "
                       "through one of its jobs)")
        answers = trip.get("answers")
        if "answers" in trip and not (isinstance(answers, list) and answers):
            out.append(f"{p}.answers: not a non-empty list of expected answers")
        reactions = trip.get("reactions")
        if "reactions" in trip and not isinstance(reactions, list):
            out.append(f"{p}.reactions: not a list of the processes an answer starts")
    invariants = data.get("invariants")
    invariants = [v for v in invariants if isinstance(v, dict)] \
        if isinstance(invariants, list) else []
    for inv in invariants:
        if "judged" in inv and inv["judged"] not in INVARIANT_JUDGED:
            out.append(f"{label}: invariants[{_item_label(inv, 0)}].judged: {inv['judged']!r} is "
                       f"not one of {', '.join(INVARIANT_JUDGED)}")
    if kind == "round-trip":
        ends = [v.get("id") for v in invariants if v.get("judged") == "end-to-end"]
        if len(ends) != len(trips):
            out.append(f"{label}: invariants: {len(ends)} judged end-to-end "
                       f"({', '.join(map(str, ends)) or 'none'}) for {len(trips)} round trip(s): "
                       "a round trip names exactly one end-to-end invariant (master spec 12.1)")
    feeders = []
    for i, job in enumerate(jobs):
        p = f"{label}: jobs[{_item_label(job, i)}]"
        for cname, value in _dict(job.get("connections")).items():
            part = http_part(cname)
            if part is None:
                continue
            if part not in parts:
                out.append(f"{p}.connections.{cname}: an HTTP connection is named for the part "
                           f"it reaches ({part}, or {part}_<w> for one of its hostnames), and "
                           f"the purpose declares no {part} part")
            if value != PUBLIC_CREDENTIAL and _credential_problem(value):
                out.append(f"{p}.connections.{cname}: {value!r} is not the HTTP credential it "
                           f"calls with ([a-z][a-z0-9_]{{0,62}}) or {PUBLIC_CREDENTIAL} for a "
                           "public endpoint (spec D354)")
        if "feeder" in job:
            feeders.append(job["name"])
            if job["feeder"] == job.get("name") or job["feeder"] not in names:
                out.append(f"{p}.feeder: {job['feeder']} is not another job of the purpose (a "
                           "periodic job's daily feeder, the witness within the aging)")
    history = data.get("history")
    if feeders and "history" not in data:
        out.append(f"{label}: history: missing (a periodic purpose, jobs "
                   f"{', '.join(map(str, feeders))} naming their feeder, plants its past "
                   "periods' outputs: material/history.sql; master spec 12.1)")
    # A history with no feeder is accepted (v0.5 chunk 29's (c); purposes 14
    # and 16, spec D366, D404): it plants a past no periodic job extends.
    if isinstance(history, str):
        path = _inside(purpose_dir, history)
        if path is None or not path.is_file() or not history.startswith("material/"):
            out.append(f"{_rel(purpose_dir / history, base)}: missing file (history, a file of "
                       "material/)")
    _check_purpose_ddl(purpose_dir, data, label, base, parts, out)
    endpoints = purpose_dir / "material" / "api"
    if endpoints.is_dir():
        if "api" not in parts:
            out.append(f"{_rel(endpoints, base)}/: endpoint material, but the purpose declares "
                       "no api part")
        for node_dir in sorted(endpoints.iterdir()):
            _check_endpoint_material(node_dir, base, out)
    classification = data.get("classification")
    if "classification" in data:
        columns = _dict(classification).get("columns")
        if not (isinstance(columns, dict) and columns):
            out.append(f"{label}: classification.columns: not a non-empty map of column -> "
                       "class")
        for key, cls in _dict(columns).items():
            p = f"{label}: classification.columns.{key}"
            if not (isinstance(key, str) and SCENARIO_CLASSIFICATION_KEY_RE.match(key)):
                out.append(f"{p}: {key!r} is not <database>.<table>.<column> "
                           "(<database>.<schema>.<table>.<column> outside public)")
            if cls not in CLASSES:
                out.append(f"{p}: {cls!r} is not a class ({', '.join(CLASSES)})")


def _check_endpoint_material(node_dir, base, out):
    """material/api/<node>/: routes/ and db/, one <name>.py of each per
    endpoint (formats.md "Purpose definition"; W1 item 5), and optionally
    api.yaml, the endpoints' hosts and credentials and their connections,
    checked as a domain's producers/api/<node>/api.yaml is; when present, its
    endpoints are exactly those of routes/ (capture W4 item 0; spec D438)."""
    rel = _rel(node_dir, base)
    if not node_dir.is_dir() or not NAME_RE.match(node_dir.name):
        out.append(f"{rel}: not a folder named for an api node")
        return
    found, api = {}, None
    for entry in sorted(node_dir.iterdir()):
        if entry.is_file() and entry.name in API_FRAGMENT_FILES:
            api = _load_yaml(entry, f"{rel}/{entry.name}", out, strict=True)
            continue
        if not (entry.is_dir() and entry.name in API_FRAGMENT_FOLDERS):
            out.append(f"{rel}/{entry.name}: not endpoint material (api.yaml, routes/, db/)")
            continue
        found[entry.name] = {p.stem for p in entry.iterdir() if p.suffix == ".py"}
        for p in sorted(entry.iterdir()):
            if p.suffix != ".py" or not ENDPOINT_RE.match(p.stem):
                out.append(f"{rel}/{entry.name}/{p.name}: not <endpoint>.py ([a-z][a-z0-9_]*)")
    routes, db = found.get("routes", set()), found.get("db", set())
    for name in sorted(routes ^ db):
        lacking = "db" if name in routes else "routes"
        out.append(f"{rel}/{lacking}/{name}.py: missing (each endpoint is served by "
                   "routes/<name>.py and db/<name>.py)")
    if api is None:
        return
    shown = f"{rel}/api.yaml"
    if not isinstance(api, dict):
        out.append(f"{shown}: top level: not a mapping ({', '.join(API_YAML_KEYS)})")
        return
    for key in api:
        if key not in API_YAML_KEYS:
            out.append(f"{shown}: {key}: not a key of a api.yaml fragment "
                       f"({', '.join(API_YAML_KEYS)})")
    _check_api_fragment(shown, api, out)
    endpoints = api.get("endpoints", {})
    named = set(endpoints) if isinstance(endpoints, dict) else set()
    for name in sorted(named - routes, key=str):
        out.append(f"{shown}: endpoints.{name}: routes/{name}.py does not exist (api.yaml "
                   "names exactly the endpoints of routes/)")
    for name in sorted(routes - named):
        out.append(f"{rel}/routes/{name}.py: not an endpoint of api.yaml (api.yaml names "
                   "exactly the endpoints of routes/)")


def _check_purpose_http(purpose, pid, part, runner, sdir, p, out):
    """Each HTTP connection of a purpose's job maps to the credential the
    runner's schedule connection names, or public when it names none (spec
    D354)."""
    jobs = {j.get("name"): j for j in _dict(_seed_yaml(runner, sdir, "jobs.yaml")).get("jobs") or []
            if isinstance(j, dict)}
    conns = _dict(_dict(_seed_yaml(runner, sdir, "schedule.yaml")).get("connections"))
    for job in _runner_jobs(purpose, part):
        if job.get("name") not in jobs:
            continue                         # reported by the jobs' check
        mapped = _dict(jobs[job["name"]].get("connections"))
        for cname, value in _dict(job.get("connections")).items():
            part = http_part(cname)
            if part is None or cname not in mapped:
                continue
            conn = _dict(conns.get(mapped[cname]))
            where = f"{runner.get('name')}'s job {job['name']} connection {cname} ({mapped[cname]})"
            if conn.get("driver") != "http":
                out.append(f"{p}: {where} is not an http connection, but purpose {pid} names "
                           f"{cname} for the {part} part it reaches")
                continue
            expected = conn.get("credential", PUBLIC_CREDENTIAL)
            if value != expected:
                out.append(f"{p}: purpose {pid}'s job {job['name']} maps {cname} to {value}, but "
                           f"{where} calls with {expected} (spec D354)")


def _check_purpose_ddl(purpose_dir, data, label, base, parts, out):
    """ddl: (capture W3 addendum, item 6 (e); chunk 29b): a non-empty mapping
    from database parts the purpose declares (source, source_<w>, target;
    W4 item 0) to files of material/, each existing."""
    if "ddl" not in data:
        return
    ddl = data.get("ddl")
    if not (isinstance(ddl, dict) and ddl):
        out.append(f"{label}: ddl: {ddl!r} is not a non-empty map of a database part -> its "
                   "DDL file (ddl: {target: material/target-ddl.sql})")
        return
    for part, rel in ddl.items():
        p = f"{label}: ddl.{part}"
        if not is_database_part(part) or part not in _dict(parts):
            out.append(f"{p}: not a database part the purpose declares ("
                       f"{', '.join(k for k in _dict(parts) if is_database_part(k)) or 'none'})")
            continue
        path = _inside(purpose_dir, rel) if isinstance(rel, str) else None
        if path is None or not path.is_file() or not rel.startswith("material/"):
            out.append(f"{_rel(purpose_dir / str(rel), base)}: missing file (ddl.{part}, a file "
                       "of material/)")


def purpose_ddl(purpose):
    """[(part, relative file)] of a purpose.yaml's ddl:, its well-formed
    entries, in the order the purpose's parts: lists them (W3 addendum)."""
    ddl = _dict(_dict(purpose).get("ddl"))
    order = list(_dict(_dict(purpose).get("parts")))
    parts = sorted((p for p in ddl if isinstance(ddl[p], str)),
                   key=lambda p: order.index(p) if p in order else len(order))
    return [(p, ddl[p]) for p in parts]


def domain_locations(data):
    """{node/database} every domains: entry's at: places a database at."""
    entries = _dict(data).get("domains")
    return {loc for e in entries if isinstance(e, dict) for _, loc in _domain_entry_locations(e)} \
        if isinstance(entries, list) else set()


def _check_purpose_ops(data, purpose, pid, parts, p, out):
    """A purpose's own tables in a domain's database live in schema ops
    (master spec 12.1): each trace table on a database part placed at a
    domains: entry's at:."""
    placed = {loc for e in data.get("domains") or [] if isinstance(e, dict)
              for _, loc in _domain_entry_locations(e)} if isinstance(data.get("domains"), list) \
        else set()
    if not placed:
        return
    for i, item in enumerate(purpose.get("trace") or []):
        if not isinstance(item, dict) or not isinstance(item.get("table"), str):
            continue
        part = item.get("part")
        if not is_database_part(part) or parts.get(part) not in placed:
            continue
        schema = item["table"].split(".")[0] if "." in item["table"] else "public"
        if schema != OPS_SCHEMA:
            out.append(f"{p}: trace[{i}].table {item['table']} lies in {parts[part]}, a domain's "
                       f"database: a purpose's own tables there live in schema {OPS_SCHEMA} "
                       "(master spec 12.1)")


# --- v0.5: the data register (build plan chunk 17b; master spec 6.2, 6.3,
# --- 13.2, 13.3; formats.md "Scenario"; capture W4 item 1; spec D434) ---

REGISTER_FILE = "gm/data-register.yaml"     # the true register (generated)
REGISTER_SKILL = "the data-register skill"
REGISTER_FIELDS = ("purpose", "people", "data", "where", "shared_with", "kept_for")
REGISTER_TOP_KEYS = ("generated_from", "controller", "contact", "policy", "entries", "internal",
                     "index")
REGISTER_ENTRY_KEYS = ("id", "department", "name") + REGISTER_FIELDS
REGISTER_INTERNAL_KEYS = ("id", "department", "name", "where", "kept_for")
REGISTERED_CLASSES = ("personal", "customer-linked")   # listed column by column
FIXTURE_PREFIX = "fixture-"         # a test fixture: exempt from the register (spec D434)
CATALOG_PREFIX = "catalog/"         # generated_from's prefix for a catalogue file
_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
COMPOSITION_FILE = "composition.yaml"
COHERENCE_RECORD_KEY = "coherence"     # composition.yaml's record of the coherence check
_COHERENCE_RECORD_RE = re.compile(r"^coherence\s*:(\s|$)")


def register_inputs(data, sdir, catalog_root=REPO_ROOT):
    """{label: path} of the files a scenario's true register is generated
    from (W4 item 1), in generated_from's order: scenario.yaml,
    composition.yaml (with domains:), governance's classification and
    policy, the bastion's partners.md when mapped, gm/answer-key.yaml, then
    `catalog/domains/<id>/<fragment>` for each composed domain (domains:,
    or domain:) and `catalog/purposes/<id>/purpose.yaml` for each purposes:
    entry. Labels are scenario-relative, a catalogue file's prefixed
    catalog/."""
    sdir, root = Path(sdir), Path(catalog_root)
    found = {"scenario.yaml": sdir / "scenario.yaml"}
    if isinstance(data.get("domains"), list):
        found[COMPOSITION_FILE] = sdir / COMPOSITION_FILE
    gov = _dict(data.get("governance"))
    for key in ("classification", "policy"):
        if isinstance(gov.get(key), str):
            found[gov[key]] = sdir / gov[key]
    for node in data.get("nodes") or []:
        if isinstance(node, dict) and node.get("role") == "bastion":
            rel = _dict(node.get("seed_files")).get(PARTNERS_SEED_FILE)
            if isinstance(rel, str):
                found[rel] = sdir / rel
    found["gm/answer-key.yaml"] = sdir / "gm" / "answer-key.yaml"
    domains = [e.get("id") for e in data.get("domains") or [] if isinstance(e, dict)] \
        if isinstance(data.get("domains"), list) else [data.get("domain")]
    for did in domains:
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        meta = _yaml_or_none(root / "domains" / did / "domain.yaml")
        fragment = _dict(meta).get("register")
        rel = f"domains/{did}/{fragment if isinstance(fragment, str) else 'data/register.yaml'}"
        found[CATALOG_PREFIX + rel] = root / rel
    for entry in data.get("purposes") or [] if isinstance(data.get("purposes"), list) else []:
        pid = _dict(entry).get("id")
        if isinstance(pid, str) and PURPOSE_ID_RE.match(pid):
            rel = f"purposes/{pid}/purpose.yaml"
            found[CATALOG_PREFIX + rel] = root / rel
    return found


def _yaml_or_none(path):
    try:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None


def file_digest(path):
    """`sha256:<hex>` of a file's bytes, None when it cannot be read."""
    try:
        return "sha256:" + hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def coherence_span(lines):
    """(start, end) of a composition.yaml's top-level `coherence:` key and
    the indented, non-blank lines under it, in `lines` (its lines, ends
    kept); None when absent. The span load-data rewrites
    (coherence.rewrite_record) and the register's digest leaves out (spec
    D465)."""
    start = next((i for i, ln in enumerate(lines) if _COHERENCE_RECORD_RE.match(ln)), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines) and lines[end][:1] in (" ", "\t") and lines[end].strip():
        end += 1
    return start, end


def register_digest(rel, path):
    """The register's digest of its input `rel` (generated_from:):
    file_digest, but composition.yaml's taken without its coherence_span,
    the record load-data rewrites and the register never reads (spec D465);
    a file without the key digests as its bytes. None when it cannot be
    read."""
    if rel != COMPOSITION_FILE:
        return file_digest(path)
    try:
        raw = Path(path).read_bytes()
    except OSError:
        return None
    try:
        lines = raw.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        lines = None
    span = coherence_span(lines) if lines is not None else None
    if span is not None:
        raw = "".join(lines[:span[0]] + lines[span[1]:]).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def register_absent(answer_key):
    """Whether the answer key declares the handout absent: a register_diff
    [{absent: true}] (master spec 6.3, T305)."""
    for entry in _dict(answer_key).get("instances") or []:
        diff = _dict(entry).get("register_diff")
        if isinstance(diff, list) and any(_dict(i).get("absent") is True for i in diff):
            return True
    return False


def _register_required(data):
    """A played scenario listing domains: (spec D335, D434); a fixture
    exempt."""
    sid = data.get("id")
    return isinstance(data.get("domains"), list) \
        and not (isinstance(sid, str) and sid.startswith(FIXTURE_PREFIX))


def _check_data_register(data, nodes, answer_key, sdir, catalog_root, out):
    """The data register (master spec 6.2, 13.2, 13.3; W4 item 1; spec D434):
    required of a played scenario listing domains:, a fixture exempt; when a
    scenario has one (governance.register, gm/data-register.yaml), checked
    in full: the handout mapped and present unless the answer key declares
    it absent; the digests recomputed (a stale register refused); the
    coverage; each register_diff against the true register."""
    label = "scenario.yaml"
    gov = data.get("governance")
    handout = _dict(gov).get("register")
    true_path = Path(sdir) / REGISTER_FILE
    bastions = [n for n in nodes if n.get("role") == "bastion"]
    if handout is None and not true_path.is_file():
        if _register_required(data):
            out.append(f"{label}: governance.register: missing: a scenario listing domains: "
                       f"hands the players a data register, generated with {REGISTER_SKILL} "
                       "(governance.register, gm/data-register.yaml; master spec 13.2; a "
                       f"fixture, id {FIXTURE_PREFIX}*, exempt, spec D434)")
        for node in bastions:
            if REGISTER_SEED_FILE in _dict(node.get("seed_files")):
                out.append(f"{label}: nodes[{node.get('name')}].seed_files.{REGISTER_SEED_FILE}: "
                           "a scenario without governance.register hands the players no data "
                           "register, so its bastion maps none")
        return
    if not isinstance(handout, str):
        out.append(f"{label}: governance.register: missing ({REGISTER_FILE} exists: the handout "
                   "is player/data-register.md, mapped to the bastion's data-register.md)")
        handout = None
    absent = register_absent(answer_key)
    hpath = _inside(sdir, handout) if handout else None
    for node in bastions:
        mapped = _dict(node.get("seed_files")).get(REGISTER_SEED_FILE)
        p = f"{label}: nodes[{node.get('name')}].seed_files.{REGISTER_SEED_FILE}"
        if absent and mapped is not None:
            out.append(f"{p}: mapped, but the answer key declares the register absent (a "
                       "register_diff [{absent: true}]): the bastion hands over none")
        elif not absent and mapped is None:
            out.append(f"{p}: missing (the bastion maps {REGISTER_SEED_FILE} to "
                       f"governance.register {handout}; master spec 13.2)")
        elif not absent and handout and mapped != handout:
            out.append(f"{p}: {mapped}, not governance.register {handout}")
    if handout and not absent and (hpath is None or not hpath.is_file()):
        out.append(f"{handout}: missing file (the data register handout; generate it with "
                   f"{REGISTER_SKILL}; absent only when the answer key declares it so)")
    elif handout and absent and hpath is not None and hpath.is_file():
        out.append(f"{handout}: present, but the answer key declares the register absent: "
                   f"regenerate with {REGISTER_SKILL}")
    if not true_path.is_file():
        out.append(f"{REGISTER_FILE}: missing file (the true register; generate it with "
                   f"{REGISTER_SKILL})")
        return
    register = _load_yaml(true_path, REGISTER_FILE, out, strict=True)
    if not isinstance(register, dict):
        if register is not None:
            out.append(f"{REGISTER_FILE}: top level: not a mapping")
        return
    for key in REGISTER_TOP_KEYS:
        if key not in register:
            out.append(f"{REGISTER_FILE}: {key}: missing")
    _check_register_digests(register, data, sdir, catalog_root, out)
    ids = _check_register_entries(register, data, out)
    _check_register_coverage(register, data, sdir, catalog_root, out)
    _check_register_diffs(answer_key, register, ids, out)


def _check_register_digests(register, data, sdir, catalog_root, out):
    stale = f"stale register: regenerate with {REGISTER_SKILL}"
    listed = register.get("generated_from")
    if not isinstance(listed, dict):
        out.append(f"{REGISTER_FILE}: generated_from: not a mapping of each input's path to "
                   f"sha256:<hex>: {stale}")
        return
    expected = register_inputs(data, sdir, catalog_root)
    for rel, path in expected.items():
        if rel not in listed:
            out.append(f"{REGISTER_FILE}: generated_from: {rel} not listed, an input of the "
                       f"register: {stale}")
            continue
        digest = register_digest(rel, path)
        if digest is None:
            out.append(f"{REGISTER_FILE}: generated_from: {rel}: the file cannot be read: {stale}")
        elif listed[rel] != digest:
            out.append(f"{REGISTER_FILE}: generated_from: {rel} changed since the register was "
                       f"generated (its digest differs): {stale}")
    for rel in listed:
        if rel not in expected:
            out.append(f"{REGISTER_FILE}: generated_from: {rel} is no input of the register "
                       f"(no longer composed, mapped or named): {stale}")
        elif not (isinstance(listed[rel], str) and _DIGEST_RE.match(listed[rel])):
            out.append(f"{REGISTER_FILE}: generated_from: {rel}: {listed[rel]!r} is not "
                       "sha256:<64 hex digits>")


def _where_locations(item):
    """The node/database locations of a register record's where:."""
    where = _dict(item).get("where")
    return [w["at"] for w in where if isinstance(w, dict) and isinstance(w.get("at"), str)] \
        if isinstance(where, list) else []


def _check_register_entries(register, data, out):
    """Each record's keys and id; the index against the wheres. Returns
    the entry ids."""
    ids, located, seen = [], {}, set()
    for section, keys in (("entries", REGISTER_ENTRY_KEYS), ("internal", REGISTER_INTERNAL_KEYS)):
        records = register.get(section)
        if section in register and not isinstance(records, list):
            out.append(f"{REGISTER_FILE}: {section}: not a list")
            continue
        for i, record in enumerate(records or []):
            if not isinstance(record, dict):
                out.append(f"{REGISTER_FILE}: {section}[{i}]: not a mapping")
                continue
            rid = record.get("id")
            p = f"{REGISTER_FILE}: {section}[{rid if isinstance(rid, str) else i}]"
            for key in keys:
                if key not in record:
                    out.append(f"{p}.{key}: missing")
            if rid in seen:
                out.append(f"{p}: id {rid} twice in the register")
            seen.add(rid)
            if section == "entries":
                ids.append(rid)
            for at in _where_locations(record):
                located.setdefault(at, []).append(rid)
            if not _where_locations(record):
                out.append(f"{p}.where: no location ({{at: <node>/<database>, tables: [...]}})")
            kept = record.get("kept_for")
            if "kept_for" in record and not (isinstance(kept, dict)
                                             and kept.get("then") in RETENTION_ENDS
                                             and "period" in kept):
                out.append(f"{p}.kept_for: not {{period, then}}, then "
                           f"{' or '.join(RETENTION_ENDS)}")
    index = register.get("index")
    if "index" in register and not isinstance(index, dict):
        out.append(f"{REGISTER_FILE}: index: not a mapping of node/database to its records")
        index = {}
    for at, held in located.items():
        listed = _dict(index).get(at)
        if not isinstance(listed, list) or sorted(map(str, listed)) != sorted(map(str, held)):
            out.append(f"{REGISTER_FILE}: index.{at}: {listed!r}, not the records whose where "
                       f"holds it ({', '.join(map(str, held))})")
    for at in _dict(index):
        if at not in located:
            out.append(f"{REGISTER_FILE}: index.{at}: no record's where holds it")
    return ids


def _classified(path):
    content = _yaml_or_none(path)
    columns = _dict(_dict(content).get("columns"))
    return {k: v for k, v in columns.items() if isinstance(k, str)}


def _check_register_coverage(register, data, sdir, catalog_root, out):
    """Coverage (master spec 13.3; W4 item 1): every personal and
    customer-linked column of the classification copy and the purposes'
    classification: in exactly one entry under its class; every activity of
    the composed fragments once; every governance: location in a where,
    every outbound flow as a flow; every node/database holding a classified
    table in a where. A miss is a generation error, never a fault."""
    gen = f"a generation error: regenerate with {REGISTER_SKILL}"
    classes = {}
    gov = _dict(data.get("governance"))
    if isinstance(gov.get("classification"), str):
        path = _inside(sdir, gov["classification"])
        classes.update(_classified(path) if path is not None else {})
    root = Path(catalog_root)
    for entry in data.get("purposes") or [] if isinstance(data.get("purposes"), list) else []:
        pid = _dict(entry).get("id")
        if isinstance(pid, str) and PURPOSE_ID_RE.match(pid):
            purpose = _yaml_or_none(root / "purposes" / pid / "purpose.yaml")
            classes.update(_classified_purpose(purpose))
    held = {}
    entries = [e for e in register.get("entries") or [] if isinstance(e, dict)] \
        if isinstance(register.get("entries"), list) else []
    internal = [e for e in register.get("internal") or [] if isinstance(e, dict)] \
        if isinstance(register.get("internal"), list) else []
    for entry in entries:
        rid = entry.get("id")
        listed = _dict(entry.get("data"))
        for cls, keys in listed.items():
            if cls not in REGISTERED_CLASSES:
                out.append(f"{REGISTER_FILE}: entries[{rid}].data.{cls}: not "
                           f"{' or '.join(REGISTERED_CLASSES)} (internal columns are not listed)")
                continue
            for key in keys if isinstance(keys, list) else []:
                held.setdefault(key, []).append((rid, cls))
    for key, cls in sorted(classes.items()):
        if cls not in REGISTERED_CLASSES:
            continue
        found = held.get(key, [])
        if not found:
            out.append(f"{REGISTER_FILE}: {cls} column {key} is in no entry: {gen}")
        elif len(found) > 1:
            out.append(f"{REGISTER_FILE}: column {key} is in {len(found)} entries "
                       f"({', '.join(str(r) for r, _ in found)}); each in exactly one: {gen}")
        elif found[0][1] != cls:
            out.append(f"{REGISTER_FILE}: entries[{found[0][0]}].data: {key} listed as "
                       f"{found[0][1]}, which the classification classes {cls}: {gen}")
    for key, found in sorted(held.items()):
        if classes.get(key) not in REGISTERED_CLASSES:
            out.append(f"{REGISTER_FILE}: entries[{found[0][0]}].data: {key} is not a "
                       f"{' or '.join(REGISTERED_CLASSES)} column of the classification copy "
                       f"or a purpose's classification: {gen}")
    records = [r.get("id") for r in entries + internal]
    domains = [e.get("id") for e in data.get("domains") or [] if isinstance(e, dict)] \
        if isinstance(data.get("domains"), list) else [data.get("domain")]
    for did in domains:
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        meta = _yaml_or_none(root / "domains" / did / "domain.yaml")
        fragment = _dict(meta).get("register")
        content = _yaml_or_none(root / "domains" / did /
                                (fragment if isinstance(fragment, str) else "data/register.yaml"))
        for act in _dict(content).get("activities") or []:
            aid = _dict(act).get("id")
            if isinstance(aid, str) and records.count(aid) != 1:
                out.append(f"{REGISTER_FILE}: activity {aid} (domains/{did}) is "
                           f"{'in no' if not records.count(aid) else 'in more than one'} entry "
                           f"or internal line: {gen}")
    wheres = {at for r in entries + internal for at in _where_locations(r)}
    flows = {s.get("flow") for e in entries for s in e.get("shared_with") or []
             if isinstance(e.get("shared_with"), list) and isinstance(s, dict)}
    for cls, rules in _dict(gov.get("classes")).items():
        locations = _dict(rules).get("locations")
        for at in locations if isinstance(locations, list) else []:
            if isinstance(at, str) and at not in wheres:
                out.append(f"{REGISTER_FILE}: governance.classes.{cls} location {at} is in no "
                           f"entry's where: {gen}")
        outbound = _dict(rules).get("outbound")
        for flow in outbound if isinstance(outbound, list) else []:
            to = _dict(flow).get("to")
            if isinstance(to, str) and to not in flows:
                out.append(f"{REGISTER_FILE}: governance.classes.{cls}'s outbound flow to {to} "
                           f"is no entry's shared_with flow: {gen}")
    for at in sorted(_classified_locations(data, classes)):
        if at not in wheres:
            out.append(f"{REGISTER_FILE}: {at} holds classified tables but is in no entry's "
                       f"where: {gen}")


def _classified_purpose(purpose):
    columns = _dict(_dict(_dict(purpose).get("classification")).get("columns"))
    return {k: v for k, v in columns.items() if isinstance(k, str)}


def _classified_locations(data, classes):
    """The node/database locations holding a classified table: each
    database of a classification key, at the locations the scenario's
    domains: at:, purposes' parts and governance: place it."""
    by_db = {}
    places = []
    for entry in data.get("domains") or [] if isinstance(data.get("domains"), list) else []:
        places += [loc for _, loc in _domain_entry_locations(entry)]
    for entry in data.get("purposes") or [] if isinstance(data.get("purposes"), list) else []:
        places += [v for v in _dict(_dict(entry).get("parts")).values()
                   if isinstance(v, str) and "/" in v]
    for location in places:
        if isinstance(location, str) and AT_RE.match(location):
            by_db.setdefault(location.partition("/")[2], set()).add(location)
    found = set()
    for key in classes:
        found |= by_db.get(key.partition(".")[0], set())
    return found


def _check_register_diffs(answer_key, register, ids, out):
    """Each register_diff item names an entry of the true register and one
    of its fields (W4 item 1)."""
    for entry in _dict(answer_key).get("instances") or []:
        diff = _dict(entry).get("register_diff")
        for i, item in enumerate(diff if isinstance(diff, list) else []):
            if not isinstance(item, dict) or "absent" in item:
                continue
            p = f"gm/answer-key.yaml: instances[{entry.get('instance')}].register_diff[{i}]"
            if "entry" in item and item["entry"] not in ids:
                out.append(f"{p}.entry: {item['entry']!r} is no entry of {REGISTER_FILE}")
            if "field" in item and item["field"] not in REGISTER_FIELDS:
                out.append(f"{p}.field: {item['field']!r} is not one of "
                           f"{', '.join(REGISTER_FIELDS)}")


# --- v0.6: the format's new keys but the network overview's (build plan
# --- chunk 3; master spec 6.1 to 6.4, 6.9, 6.10, 7.6; capture W1 items 0, 1,
# --- 4 and 5 of specs/versions/v0.6/wave-log.md) ---

BASE_KEYS = ("os", "version")       # brick.yaml's base: (W1 item 1)
FAKE_SUPPORTS = ("supported", "tail-only", "real-only")
TAIL_ONLY = "tail-only"
REAL_ONLY = "real-only"
PLANT_IN = ("any", "tail")
FAKE_KEYS = ("support", "reason", "tail_minimum", "tail_covers", "plant_in", "fill")
FILL_KEYS = ("emulate",)
SCENARIO_TIME_RE = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")    # "HH:MM", scenario time
# {NAME} in a history entry's strings and a seed change's lines: a fault
# parameter's name upper-cased, - as _ (as FAULT_<NAME>), never a PromQL label
# set ({job="x"}) nor the scenario's {{customer_timezone}}.
FAULT_PLACEHOLDER_RE = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
INSTANCE_NODE = "INSTANCE_NODE"     # a history signature's: the instance's node: (W1 item 4)
HISTORY_NONE = "none"
SUPPRESSED_BY = "suppressed_by"
# kind -> (required, optional) fields, each with its form (W1 item 4's table)
HISTORY_KINDS = {
    "counter_per_call": ({"series": "string", "key": "string", "per_call": "number"},
                         {"node": "string"}),
    "gauge_sawtooth": ({"series": "string", "period": "duration", "amplitude": "number"},
                       {"phase": "duration"}),
    "gauge_before": ({"series": "string", "value": "number"}, {}),
    "daily_spike": ({"series": "string", "at": "time", "duration": "duration",
                     "value": "number"}, {}),
    "remove": ({"series": "string"}, {}),
    "queue": ({"key": "string"}, {"node": "string", "service": "effect", "lock": "effect"}),
    HISTORY_NONE: ({}, {}),
}
QUEUE_EFFECTS = ("service", "lock")
DOCUMENTATION_FAMILY = "documentation"
DOCS_OVERVIEW_PREFIX = "docs-overview-"
OVERVIEW_SEED_FILE = "network-overview.md"   # the bastion's seventh seed file (master spec 6.1)
GENERATED_HANDOUTS = (REGISTER_SEED_FILE, OVERVIEW_SEED_FILE)   # never lines: (master spec 6.3)
PARTNERS_HANDOUT = "player/partners.md"      # where partners.md maps (master spec 6.10)
ADMITTED_KEYS = ("by", "title", "text", "from", "until")


def _check_brick_base(data, label, out):
    """`base:` (master spec 6.4, 6.9; W1 item 1): a map of exactly os and
    version, both non-empty strings; an unquoted 13 is refused, since the
    brick's tests compare strings. Its presence is the template's."""
    if "base" not in data:
        return                               # reported against the template
    base = data["base"]
    if not isinstance(base, dict):
        out.append(f"{label}: base: not a map {{os: <name>, version: \"<version>\"}} (master "
                   "spec 6.4)")
        return
    unknown = sorted(str(k) for k in base if k not in BASE_KEYS)
    if unknown:
        out.append(f"{label}: base: {', '.join(unknown)}: not a key of base (os and version "
                   "only)")
    for key in BASE_KEYS:
        value = base.get(key)
        if key not in base:
            out.append(f"{label}: base.{key}: missing")
        elif not (isinstance(value, str) and value.strip()):
            hint = " (quote it: the tests compare strings)" if value is not None else ""
            out.append(f"{label}: base.{key}: {value!r} is not a non-empty string{hint}")


def _fault_parameter_names(data):
    """{NAME: parameter} of a fault's parameters, NAME as in {NAME}."""
    params = data.get("parameters")
    return {str(p).upper().replace("-", "_"): p
            for p in (params if isinstance(params, dict) else {})}


def _check_fault_v06(data, label, out):
    """v0.6's fault keys (master spec 6.3, 6.9, 6.10; W1 items 4 and 5):
    aging.fake, history:, the documentation family, seed_changes[].lines."""
    names = _fault_parameter_names(data)
    fake = _check_fake_aging(data, label, out)
    _check_history(data, fake, names, label, out)
    _check_documentation_family(data, label, out)
    injection = _dict(data.get("injection"))
    changes = injection.get("seed_changes")
    for i, change in enumerate(changes if isinstance(changes, list) else []):
        if isinstance(change, dict) and "lines" in change:
            _check_change_lines(change, f"{label}: injection.seed_changes[{i}].lines", names,
                                out)


def _check_fake_aging(data, label, out):
    """`aging.fake` (master spec 6.3, 6.9, 9.5; W1 item 4): support and
    reason required; tail_minimum and tail_covers only on tail-only, which
    needs the tail one of three ways; plant_in any or tail; fill.emulate a
    list. Returns the support when it is one, else None."""
    aging = _dict(data.get("aging"))
    if "fake" not in aging:
        return None
    p = f"{label}: aging.fake"
    fake = aging["fake"]
    if not isinstance(fake, dict):
        out.append(f"{p}: not a map (support, reason, ...; absent: not assessed)")
        return None
    unknown = sorted(str(k) for k in fake if k not in FAKE_KEYS)
    if unknown:
        out.append(f"{p}: {', '.join(unknown)}: not a key of aging.fake ({', '.join(FAKE_KEYS)})")
    support = fake.get("support")
    if "support" not in fake:
        out.append(f"{p}.support: missing ({' | '.join(FAKE_SUPPORTS)})")
    elif support not in FAKE_SUPPORTS:
        out.append(f"{p}.support: {support!r} is not one of {', '.join(FAKE_SUPPORTS)}")
        support = None
    reason = fake.get("reason")
    if not (isinstance(reason, str) and reason.strip()):
        out.append(f"{p}.reason: missing or empty (one sentence: why this support)")
    for key in ("tail_minimum", "tail_covers"):
        if key in fake and support is not None and support != TAIL_ONLY:
            out.append(f"{p}.{key}: only on a tail-only fault (support {support}; master "
                       "spec 6.10)")
    if "tail_minimum" in fake:
        try:
            parse_duration(fake["tail_minimum"])
        except ValueError as exc:
            out.append(f"{p}.tail_minimum: {exc}")
    if "tail_covers" in fake:
        covers = fake["tail_covers"]
        if not (isinstance(covers, list) and covers):
            out.append(f'{p}.tail_covers: not a non-empty list of quoted "HH:MM" (scenario time)')
        for value in covers if isinstance(covers, list) else []:
            if not (isinstance(value, str) and SCENARIO_TIME_RE.match(value)):
                hint = " (unquoted, YAML reads HH:MM as a number)" if _is_int(value) else ""
                out.append(f'{p}.tail_covers: {value!r} is not a quoted "HH:MM", 24-hour, '
                           f"scenario time{hint}")
    if "plant_in" in fake and fake["plant_in"] not in PLANT_IN:
        out.append(f"{p}.plant_in: {fake['plant_in']!r} is not {' or '.join(PLANT_IN)}")
    if "fill" in fake:
        fill = fake["fill"]
        if not isinstance(fill, dict):
            out.append(f"{p}.fill: not a map {{emulate: [...]}}")
        else:
            unknown = sorted(str(k) for k in fill if k not in FILL_KEYS)
            if unknown:
                out.append(f"{p}.fill: {', '.join(unknown)}: not a key of fill (emulate)")
            emulate = fill.get("emulate", [])
            if not (isinstance(emulate, list)
                    and all(isinstance(e, str) and e.strip() for e in emulate)):
                out.append(f"{p}.fill.emulate: not a list of what the fill imitates "
                           "([held-snapshot]; may be [])")
    if support == TAIL_ONLY and not ("tail_minimum" in fake or "tail_covers" in fake
                                     or fake.get("plant_in") == "tail"):
        out.append(f"{p}: support tail-only, but neither tail_minimum, tail_covers nor "
                   "plant_in: tail says how it needs the tail (master spec 9.5)")
    return support


def _check_history(data, support, names, label, out):
    """`history:` (master spec 6.3, 6.9, 6.10; W1 item 4): a non-empty list
    of entries shaped by their kind; mandatory on a supported or tail-only
    fault; `none` the list's only entry; {NAME} in strings only, naming a
    parameter of the fault or INSTANCE_NODE; numbers numbers, durations
    durations."""
    p = f"{label}: history"
    if "history" not in data or data["history"] in (None, []):
        if support in (TAIL_ONLY, "supported"):
            out.append(f"{p}: missing or empty, but aging.fake.support is {support}: the "
                       "history signature is mandatory unless real-only (a fault with no "
                       "Prometheus trail says - kind: none; master spec 6.10)")
        elif "history" in data:
            out.append(f"{p}: empty (a fault with no Prometheus trail says - kind: none)")
        return
    entries = data["history"]
    if not isinstance(entries, list):
        out.append(f"{p}: not a list of history entries")
        return
    kinds = [_dict(e).get("kind") for e in entries]
    if HISTORY_NONE in kinds and len(entries) > 1:
        out.append(f"{p}: kind none is the list's only entry (the fault leaves no Prometheus "
                   "trail)")
    for i, entry in enumerate(entries):
        ep = f"{p}[{i}]"
        if not isinstance(entry, dict):
            out.append(f"{ep}: not a map (kind, ...)")
            continue
        kind = entry.get("kind")
        if "kind" not in entry:
            out.append(f"{ep}.kind: missing ({', '.join(HISTORY_KINDS)})")
            continue
        if kind not in HISTORY_KINDS:
            out.append(f"{ep}.kind: {kind!r} is not one of {', '.join(HISTORY_KINDS)}")
            continue
        required, optional = HISTORY_KINDS[kind]
        for key in sorted(str(k) for k in entry
                          if k not in required and k not in optional
                          and k not in ("kind", SUPPRESSED_BY)):
            allowed = list(required) + list(optional) + [SUPPRESSED_BY]
            out.append(f"{ep}.{key}: not a field of kind {kind} ({', '.join(allowed)})")
        for key in required:
            if key not in entry:
                out.append(f"{ep}.{key}: missing (kind {kind})")
        for key, form in list(required.items()) + list(optional.items()):
            if key in entry:
                _check_history_field(entry[key], form, f"{ep}.{key}", names, out)
        if kind == "queue":
            effects = [e for e in QUEUE_EFFECTS if e in entry]
            if len(effects) != 1:
                out.append(f"{ep}: kind queue takes exactly one of service and lock "
                           f"({', '.join(effects) or 'none'} given)")
            if "lock" in entry:
                blocks = _dict(entry["lock"]).get("blocks")
                if not (isinstance(blocks, list) and blocks
                        and all(isinstance(b, str) and b for b in blocks)):
                    out.append(f"{ep}.lock.blocks: not a non-empty list of the keys it blocks")
        if SUPPRESSED_BY in entry:
            ids = entry[SUPPRESSED_BY]
            if not (isinstance(ids, list) and ids
                    and all(isinstance(f, str) and NAME_RE.match(f) for f in ids)):
                out.append(f"{ep}.{SUPPRESSED_BY}: not a non-empty list of fault ids")


def _check_history_field(value, form, p, names, out):
    if form == "string":
        if not (isinstance(value, str) and value.strip()):
            out.append(f"{p}: {value!r} is not a non-empty string")
            return
        for name in FAULT_PLACEHOLDER_RE.findall(value):
            if name != INSTANCE_NODE and name not in names:
                out.append(f"{p}: {{{name}}} names no parameter of the fault (nor "
                           f"{{{INSTANCE_NODE}}}, the instance's node)")
    elif form == "number":
        if not _is_number(value):
            out.append(f"{p}: {value!r} is not a number (measured, never a placeholder)")
    elif form == "duration":
        try:
            parse_duration(value)
        except ValueError as exc:
            out.append(f"{p}: {exc}")
    elif form == "time":
        if not (isinstance(value, str) and SCENARIO_TIME_RE.match(value)):
            out.append(f'{p}: {value!r} is not a quoted "HH:MM", 24-hour, scenario time')
    elif form == "effect":
        if not isinstance(value, dict):
            out.append(f"{p}: not a map {{median, sigma, ...}}")
            return
        for key in ("median", "sigma"):
            if not _is_number(value.get(key)):
                out.append(f"{p}.{key}: {value.get(key)!r} is not a number (measured)")


def _check_documentation_family(data, label, out):
    """Family `documentation`, ids `docs-overview-*` (master spec 6.3): a
    seed-file fault on the bastion whose seed_changes name
    network-overview.md; the network-overview skill writes the handout."""
    fid = data.get("id")
    family = data.get("family")
    injection = _dict(data.get("injection"))
    changes = injection.get("seed_changes")
    changes = [c for c in changes if isinstance(c, dict)] if isinstance(changes, list) else []
    overview = [c for c in changes if c.get("file") == OVERVIEW_SEED_FILE]
    named = isinstance(fid, str) and fid.startswith(DOCS_OVERVIEW_PREFIX)
    if family == DOCUMENTATION_FAMILY or named or overview:
        p = f"{label}"
        if family != DOCUMENTATION_FAMILY:
            why = f"id {fid}" if named else f"seed_changes name {OVERVIEW_SEED_FILE}"
            out.append(f"{p}: family: {family!r}, but {why}: a network-overview fault is family "
                       f"{DOCUMENTATION_FAMILY} (master spec 6.3)")
        if not named:
            out.append(f"{p}: id: {fid!r} is not {DOCS_OVERVIEW_PREFIX}<what>: a "
                       f"{DOCUMENTATION_FAMILY} fault's id (master spec 6.3)")
        if injection.get("kind") != "seed-file":
            out.append(f"{p}: injection.kind: {injection.get('kind')!r}, but a "
                       f"{DOCUMENTATION_FAMILY} fault is a seed-file change (master spec 6.3)")
        if not changes or len(overview) != len(changes):
            out.append(f"{p}: injection.seed_changes: a {DOCUMENTATION_FAMILY} fault changes "
                       f"{OVERVIEW_SEED_FILE}, the bastion's handout, and nothing else (master "
                       "spec 6.3)")
        bricks = _dict(data.get("applies_to")).get("bricks")
        ids = {_dict(b).get("id") for b in bricks} if isinstance(bricks, list) else set()
        if ids and ids != {"bastion"}:
            out.append(f"{p}: applies_to.bricks: {', '.join(sorted(map(str, ids)))}: a "
                       f"{DOCUMENTATION_FAMILY} fault is on the bastion alone (master spec 6.3)")


def _check_change_lines(change, p, names, out):
    """`seed_changes[].lines` (master spec 6.3, 6.9; W1 item 5, spec D510,
    D521): a non-empty list of the literal lines the change puts in the
    scenario's copy, {NAME} naming a parameter of the fault; never on a
    generated handout."""
    lines = change.get("lines")
    if change.get("file") in GENERATED_HANDOUTS:
        out.append(f"{p}: {change.get('file')} is a generated handout, whose changes the answer "
                   "key's diffs carry: no lines: (master spec 6.3)")
        return
    if not (isinstance(lines, list) and lines):
        out.append(f"{p}: not a non-empty list of the literal lines the change puts in the "
                   "scenario's copy")
        return
    for j, line in enumerate(lines):
        if not (isinstance(line, str) and line.strip()):
            out.append(f"{p}[{j}]: {line!r} is not a non-empty line (quote it)")
            continue
        if "\n" in line.strip():
            out.append(f"{p}[{j}]: one line per item, never a block")
        for name in FAULT_PLACEHOLDER_RE.findall(line):
            if name not in names:
                out.append(f"{p}[{j}]: {{{name}}} names no parameter of the fault")


# --- the scenario's v0.6 checks ---

def _check_v06(data, nodes, faults, scheduled, minimum, sdir, out):
    """v0.6's scenario checks but the network overview's (build plan chunk 3;
    master spec 6.10)."""
    _check_admitted(data, faults, scheduled, minimum, out)
    _check_partners_page(data, nodes, out)
    _check_declared_lines(data, nodes, faults, sdir, out)


def moment_before(value):
    """Seconds before hand-over of a moment `handover-<N>h`; None for `T0`
    or anything else (W1 item 4: moments written as a planting moment is)."""
    m = HANDOVER_MOMENT_RE.match(value) if isinstance(value, str) else None
    return int(m.group(1)) * 3600 if m else None


def _is_moment(value):
    return value == "T0" or moment_before(value) is not None


def _third_party_docs(data):
    """{third party id: its player_doc} of every third_parties: entry
    carrying one."""
    entries = data.get("third_parties")
    entries = entries if isinstance(entries, list) else []
    return {e["id"]: e["player_doc"] for e in entries
            if isinstance(e, dict) and isinstance(e.get("id"), str) and e.get("player_doc")}


def _check_admitted(data, faults, scheduled, minimum, out):
    """A fault instance's `admitted:` (master spec 6.9, 6.10, 7.6; spec
    D522): `by` a third party with a player_doc; `from` T0 or
    handover-<N>h, not before the instance's planting; `until`, when
    present, after `from` (and so before hand-over); `title` and `text`
    non-empty. T0 lies aging.minimum before hand-over, at hand-over with no
    scheduler node."""
    label = "scenario.yaml"
    entries = data.get("third_parties")
    ids = {e.get("id") for e in entries if isinstance(e, dict)} \
        if isinstance(entries, list) else set()
    docs = _third_party_docs(data)
    t0 = (minimum if scheduled else 0)
    for inst in data.get("fault_instances") or []:
        if not isinstance(inst, dict) or "admitted" not in inst:
            continue
        p = f"{label}: fault_instances[{inst.get('id')}].admitted"
        admitted = inst["admitted"]
        if not isinstance(admitted, dict):
            out.append(f"{p}: not a map of by, title, text, from and optionally until")
            continue
        unknown = sorted(str(k) for k in admitted if k not in ADMITTED_KEYS)
        if unknown:
            out.append(f"{p}: {', '.join(unknown)}: not a key of admitted "
                       f"({', '.join(ADMITTED_KEYS)})")
        by = admitted.get("by")
        if "by" not in admitted:
            pass                             # reported against the template
        elif by not in ids:
            out.append(f"{p}.by: {by!r} is not a third_parties: entry (master spec 6.10)")
        elif by not in docs:
            out.append(f"{p}.by: third party {by} has no player_doc: only a partner with a "
                       "player document has a status page (master spec 6.10, 7.6)")
        for key in ("title", "text"):
            value = admitted.get(key)
            if not (isinstance(value, str) and value.strip()):
                out.append(f"{p}.{key}: missing or empty (the partner's own words; master spec "
                           "6.10)")
        start, end = admitted.get("from"), admitted.get("until")
        if "from" not in admitted:
            continue                         # reported against the template
        if not _is_moment(start):
            out.append(f"{p}.from: {start!r} is not T0 or handover-<N>h (N a whole number of "
                       "hours, at least 1: before hand-over)")
            continue
        start_s = moment_before(start) if start != "T0" else t0
        plant = inst.get("plant_at", "T0")
        plant_s = moment_before(plant) if plant != "T0" else t0
        if _is_moment(plant) and start_s is not None and plant_s is not None \
                and start_s > plant_s:
            out.append(f"{p}.from: {start} is before the instance's planting ({plant}): a "
                       "partner admits the incident its fault causes, never before it is "
                       "planted (master spec 6.10, 7.6)")
        if "until" not in admitted:
            continue
        if not _is_moment(end):
            out.append(f"{p}.until: {end!r} is not T0 or handover-<N>h (N a whole number of "
                       "hours, at least 1: not after hand-over)")
            continue
        end_s = moment_before(end) if end != "T0" else t0
        if end == "T0" or (start_s is not None and end_s is not None and end_s >= start_s):
            out.append(f"{p}.until: {end} is not after from ({start}) (master spec 6.10)")


def _check_partners_page(data, nodes, out):
    """O251 (master spec 6.10; formats.md "Partners"; spec D486; W1 item 5):
    each bastion maps partners.md: player/partners.md exactly when the
    scenario's third_parties: carry a player_doc."""
    docs = bool(_third_party_docs(data))
    why = '(formats.md "Partners"; spec D486)'
    for node in nodes:
        if node.get("role") != "bastion":
            continue
        p = f"scenario.yaml: nodes[{node.get('name')}].seed_files.{PARTNERS_SEED_FILE}"
        seeds = _dict(node.get("seed_files"))
        if docs and PARTNERS_SEED_FILE not in seeds:
            out.append(f"{p}: missing: third parties carry a player_doc, but the bastion maps no "
                       f"{PARTNERS_SEED_FILE} {why}")
        elif not docs and PARTNERS_SEED_FILE in seeds:
            out.append(f"{p}: the bastion maps {PARTNERS_SEED_FILE}, but no third party carries "
                       f"a player_doc {why}")
        elif PARTNERS_SEED_FILE in seeds and seeds[PARTNERS_SEED_FILE] != PARTNERS_HANDOUT:
            out.append(f"{p}: {seeds[PARTNERS_SEED_FILE]}, not {PARTNERS_HANDOUT} {why}")


def _normal_line(text):
    """A line stripped, its runs of blanks made one space (master spec 6.10)."""
    return " ".join(text.split())


def line_found(line, copy_lines):
    """Whether `line` is in a copy's lines: a line of the copy, both
    normalised, equals it or continues it with a comment (`#` or `--`
    after a blank), anywhere in the file (master spec 6.10; W1 item 5)."""
    want = _normal_line(line)
    for have in copy_lines:
        have = _normal_line(have)
        if have == want or have.startswith(want + " #") or have.startswith(want + " --"):
            return True
    return False


def resolve_placeholders(text, values):
    """`{NAME}` in text replaced from `values` ({NAME: value}); a name with
    no value (None) is left as written."""
    def one(m):
        value = values.get(m.group(1))
        return m.group(0) if value is None else str(value)
    return FAULT_PLACEHOLDER_RE.sub(one, text)


def instance_values(fault_data, inst):
    """{NAME: value} of an instance's fault parameters, for {NAME}: the
    instance's value, else the fault's default."""
    given = _dict(inst.get("parameters"))
    values = {}
    for pname, spec in _dict(fault_data.get("parameters")).items():
        value = given.get(pname)
        if value is None:
            value = _dict(spec).get("default")
        values[str(pname).upper().replace("-", "_")] = value
    return values


def _seed_copy(node, sdir, fname):
    """(the scenario-relative path as written, [files]) of a node's copy of
    a seed change's file: its seed_files entry (a folder entry: every file
    under it), `data` its data file; (None, []) when the node has none."""
    if fname == DATA_SEED_CHANGE:
        rel = _dict(node.get("data")).get("file")
    else:
        rel = _dict(node.get("seed_files")).get(fname)
    path = _inside(sdir, rel) if isinstance(rel, str) else None
    if path is None:
        return None, []
    if path.is_dir():
        return rel, sorted(p for p in path.rglob("*") if p.is_file())
    return rel, [path] if path.is_file() else []


def _check_declared_lines(data, nodes, faults, sdir, out):
    """O269 (master spec 6.10; formats.md fault "Injection"; spec D510,
    D521; W1 item 5): each line a selected instance's seed change declares,
    its placeholders resolved, is in the node's copy of the change's file.
    A copy the node does not map is reported where the mapping is checked."""
    by_name = {n.get("name"): n for n in nodes}
    for inst in data.get("fault_instances") or []:
        if not isinstance(inst, dict):
            continue
        iid = inst.get("id")
        fault = faults.get(iid)
        node = by_name.get(inst.get("node"))
        if fault is None or not isinstance(node, dict):
            continue
        changes = _dict(fault.data.get("injection")).get("seed_changes")
        values = None
        for change in changes if isinstance(changes, list) else []:
            lines = _dict(change).get("lines")
            fname = _dict(change).get("file")
            if not isinstance(lines, list) or fname in GENERATED_HANDOUTS:
                continue
            rel, files = _seed_copy(node, sdir, fname)
            if rel is None:
                continue
            copy_lines = []
            for path in files:
                try:
                    copy_lines += path.read_text(encoding="utf-8").splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
            values = instance_values(fault.data, inst) if values is None else values
            for line in lines:
                if not (isinstance(line, str) and line.strip()):
                    continue                 # reported with the fault
                line = resolve_placeholders(line, values)
                if not line_found(line, copy_lines):
                    out.append(f'scenario.yaml: fault_instances[{iid}]: {fname}: line "{line}" '
                               f"of fault {fault.id}'s seed_changes is not in {rel}: a seed-file "
                               'change is in the scenario\'s copy from T0 (formats.md, fault '
                               '"Injection"; spec D510)')


# --- v0.6: the network overview (build plan chunk 7; master spec 6.1, 6.2,
# --- 6.5, 6.10, 8.1 to 8.4; capture W2 items 3 to 5 of
# --- specs/versions/v0.6/wave-log.md) ---

OVERVIEW_FILE = "gm/network-overview.yaml"      # the true overview (generated, sealed)
OVERVIEW_HANDOUT = "player/network-overview.md"  # the handout, the bastion's seventh seed file
OVERVIEW_SKILL = "the network-overview skill"
OVERVIEW_TOP_KEYS = ("generated_from", "header", "entries", "third_parties")
OVERVIEW_HEADER_KEYS = ("customer", "network", "bastion", "node_health", "trust")
OVERVIEW_GROUPS = ("database", "application", "integration", "monitoring")   # 8.1's order
# an entry's fields, under the names overview_diff: uses (W2 item 3; master spec 6.2)
OVERVIEW_FIELDS = ("description", "site", "system", "applications", "sizing", "databases",
                   "fed_and_used_by", "uses", "users", "third_parties", "tasks", "backups")
OVERVIEW_LIST_FIELDS = ("databases", "fed_and_used_by", "uses", "users", "third_parties",
                        "tasks", "backups")
OVERVIEW_ENTRY_KEYS = ("node", "group", "role", "access", "activity") \
    + tuple(f for f in OVERVIEW_FIELDS if f != "site")
OVERVIEW_DIFF_FIELDS = OVERVIEW_FIELDS + ("entry",)
OVERVIEW_DIFF_KEYS = ("node", "field", "true", "handed_out")
OVERVIEW_ABSENT = "absent"          # an entry diff's true or handed_out: missing or invented
TASK_SOURCES = ("jobs", "crontab", "pg_cron", "purpose")
BACKUP_KINDS = ("standby", "wal-archive", "base-backup", "vault", "check", "none")
OVERVIEW_THIRD_KEYS = ("id", "name", "hostname", "anchor")
# the access mapping (master spec 8.3): a write policy's Your access, its first word
OVERVIEW_ACCESS = {"fixable": "write", "report-only": "read-only", "no-access": "none"}
# the seed files the entries' fields read (master spec 8.2, 8.4), digested
OVERVIEW_SEEDS = ("postgresql.conf", "crontab", "jobs.yaml", "schedule.yaml", "api.yaml",
                  "exporter.conf", "sources.yaml", "health.yaml", "prometheus.yml")
OVERVIEW_FRAGMENT = "data/overview.yaml"        # a domain's overview fragment (6.5)
DOMAIN_OVERVIEW_ROLE_KEYS = ("role", "who", "reads", "writes")
DOMAIN_OVERVIEW_JOB_KEYS = ("job", "what")
USER_KEYS = ("who", "database", "role")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_ACCESS_BULLET_RE = re.compile(r"^\s*[-*]\s+\*\*Your access\*\*:\s*(.*?)\s*$")
_ENV_LINE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*=")


def overview_header_lines(header):
    """The handout's header block (W2 item 4): `# Network overview:
    <customer>`, then the network, bastion, Node health and trust lines, one
    paragraph each, as the true overview's header holds them."""
    header = _dict(header)
    return [f"# Network overview: {header.get('customer')}"] + \
        [str(header.get(k)) for k in OVERVIEW_HEADER_KEYS[1:]]


def overview_customer_nodes(data, sdir=None, catalog_root=REPO_ROOT):
    """The customer's nodes, in scenario.yaml's order: every node but the
    bastion and the third parties' (master spec 8.3; third_party_nodes)."""
    third = third_party_nodes(data, sdir, catalog_root)
    return [n for n in _dict(data).get("nodes") or [] if isinstance(n, dict)
            and n.get("role") != "bastion" and n.get("name") not in third]


def _has_overview(data, sdir):
    """A scenario with a network overview: gm/network-overview.yaml exists,
    or its bastion maps network-overview.md."""
    if (Path(sdir) / OVERVIEW_FILE).is_file():
        return True
    return any(OVERVIEW_SEED_FILE in _dict(n.get("seed_files"))
               for n in _dict(data).get("nodes") or []
               if isinstance(n, dict) and n.get("role") == "bastion")


def _composed_domains(data):
    """The composed domain ids: domains:, or v0.4's domain:."""
    if isinstance(data.get("domains"), list):
        return [e.get("id") for e in data["domains"] if isinstance(e, dict)
                and isinstance(e.get("id"), str) and PURPOSE_ID_RE.match(e["id"])]
    did = data.get("domain")
    return [did] if isinstance(did, str) and PURPOSE_ID_RE.match(did) else []


def _purpose_ids(data):
    entries = data.get("purposes")
    return [e["id"] for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)
            and PURPOSE_ID_RE.match(e["id"])] if isinstance(entries, list) else []


def overview_inputs(data, sdir, catalog_root=REPO_ROOT):
    """{label: path} of the files a scenario's network overview is generated
    from (master spec 8.4; W2 item 3), in generated_from's order:
    scenario.yaml; each customer node's seed files the fields read and its
    data file; each customer node's brick.yaml at its pinned version; each
    composed domain's overview fragment and data/cron.sql; each purposes:
    entry's purpose.yaml and ddl: files (their pg_cron jobs); the bastion's
    partners.md when mapped;
    gm/data-register.yaml when present; gm/answer-key.yaml;
    player/story.md. Labels scenario-relative, a catalogue file's prefixed
    catalog/."""
    sdir, root = Path(sdir), Path(catalog_root)
    data = _dict(data)
    found = {"scenario.yaml": sdir / "scenario.yaml"}
    customer = overview_customer_nodes(data, sdir, catalog_root)
    for node in customer:
        seeds = _dict(node.get("seed_files"))
        for fname in OVERVIEW_SEEDS:
            rel = seeds.get(fname)
            if isinstance(rel, str):
                found[rel] = sdir / rel
        rel = _dict(node.get("data")).get("file")
        if isinstance(rel, str):
            found[rel] = sdir / rel
    for node in customer:
        ref = _dict(node.get("brick"))
        if not (isinstance(ref.get("id"), str) and isinstance(ref.get("version"), str)):
            continue
        for base, prefix in ((sdir, ""), (root, CATALOG_PREFIX)):
            path = base / "bricks" / ref["id"] / "brick.yaml"
            if NAME_RE.match(ref["id"]) and path.is_file():
                found.setdefault(f"{prefix}bricks/{ref['id']}/brick.yaml", path)
                break
    for did in _composed_domains(data):
        meta = _yaml_or_none(root / "domains" / did / "domain.yaml")
        fragment = _dict(meta).get("overview")
        rel = f"domains/{did}/{fragment if isinstance(fragment, str) else OVERVIEW_FRAGMENT}"
        found[CATALOG_PREFIX + rel] = root / rel
        if (root / "domains" / did / CRON_FILE).is_file():
            rel = f"domains/{did}/{CRON_FILE}"
            found[CATALOG_PREFIX + rel] = root / rel
    for pid in _purpose_ids(data):
        rel = f"purposes/{pid}/purpose.yaml"
        found[CATALOG_PREFIX + rel] = root / rel
        for _, ddl in purpose_ddl(_yaml_or_none(root / rel)):
            found[f"{CATALOG_PREFIX}purposes/{pid}/{ddl}"] = root / "purposes" / pid / ddl
    for node in data.get("nodes") or []:
        if isinstance(node, dict) and node.get("role") == "bastion":
            rel = _dict(node.get("seed_files")).get(PARTNERS_SEED_FILE)
            if isinstance(rel, str):
                found[rel] = sdir / rel
    if (sdir / REGISTER_FILE).is_file():
        found[REGISTER_FILE] = sdir / REGISTER_FILE
    found["gm/answer-key.yaml"] = sdir / "gm" / "answer-key.yaml"
    found["player/story.md"] = sdir / "player" / "story.md"
    return found



def crontab_entries(text):
    """[(line number, schedule, command, description)] of a crontab's
    entries: blank, comment and environment lines skipped; the description
    the comment line directly above the entry (master spec 6.6; W1 item 6),
    None when there is none."""
    found = []
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        entry = line.strip()
        if not entry or entry.startswith("#") or entry.startswith("@") \
                or _ENV_LINE_RE.match(entry):
            continue
        fields = entry.split(None, 5)
        if len(fields) < 6:
            continue
        above = lines[number - 2].strip() if number > 1 else ""
        description = above.lstrip("#").strip() if above.startswith("#") else None
        found.append((number, " ".join(fields[:5]), fields[5], description or None))
    return found


def _fault_lines(data, faults, node_name, fname):
    """The lines the selected instances on `node_name` declare in a seed
    file `fname` (resolved): the faults', never the design's (master spec
    8.2, "the system as designed")."""
    found = []
    for inst in _dict(data).get("fault_instances") or []:
        if not (isinstance(inst, dict) and inst.get("node") == node_name):
            continue
        fault = (faults or {}).get(inst.get("id"))
        if fault is None:
            continue
        changes = _dict(fault.data.get("injection")).get("seed_changes")
        for change in changes if isinstance(changes, list) else []:
            lines = _dict(change).get("lines")
            if _dict(change).get("file") == fname and isinstance(lines, list):
                values = instance_values(fault.data, inst)
                found += [resolve_placeholders(ln, values) for ln in lines
                          if isinstance(ln, str) and ln.strip()]
    return found


def _read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, TypeError):
        return None


def _uri_parts(value):
    """(user, host, database) of a libpq URI or of the exporter's
    host:port/db form; None for a part not given."""
    text = value.strip().strip("'\"")
    for scheme in ("postgresql://", "postgres://"):
        if text.startswith(scheme):
            text = text[len(scheme):]
    user = None
    if "@" in text:
        user, text = text.rsplit("@", 1)
        user = user.split(":", 1)[0] or None
    text = text.split("?", 1)[0]
    hostport, _, database = text.partition("/")
    return user, hostport.split(":", 1)[0], database or None


def _monitor_connections(node, sdir):
    """[(target node, database, role, source)] of a monitoring node's seed
    (MONITOR_SEEDS): the exporter's DATA_SOURCE_URI and DATA_SOURCE_USER,
    pgwatch's enabled URI sources, health-check's instances."""
    brick_id = node_brick_id(node)
    fname = MONITOR_SEEDS.get(brick_id)
    if fname is None:
        return []
    rel, path = _seed_path(node, sdir, fname)
    if path is None:
        return []
    found = []
    if brick_id == "postgres-exporter":
        settings = {}
        for line in (_read_text(path) or "").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                settings[key.strip()] = value.strip()
        if settings.get("DATA_SOURCE_URI"):
            user, host, database = _uri_parts(settings["DATA_SOURCE_URI"])
            found.append((host, database, settings.get("DATA_SOURCE_USER") or user, rel))
        return found
    content = _yaml_or_none(path)
    if brick_id == "pgwatch":
        for entry in content if isinstance(content, list) else []:
            if isinstance(entry, dict) and entry.get("is_enabled") is True \
                    and isinstance(entry.get("conn_str"), str) and "://" in entry["conn_str"]:
                user, host, database = _uri_parts(entry["conn_str"])
                found.append((host, database, user, rel))
        return found
    instances = _dict(content).get("instances")
    for inst in instances if isinstance(instances, list) else []:
        if isinstance(inst, dict) and isinstance(inst.get("host"), str):
            found.append((inst["host"], inst.get("dbname"), inst.get("user"), rel))
    return found


def overview_connections(data, sdir, catalog_root=REPO_ROOT):
    """[(node, target node, database, role or None, source)] of every
    database connection a customer node's composed configs make to a
    customer database node (master spec 8.4's coverage): a scheduler node's
    schedule.yaml, an api node's api.yaml, a monitoring node's seed."""
    sdir = Path(sdir)
    customer = overview_customer_nodes(data, sdir, catalog_root)
    names = {n.get("name") for n in customer}
    found = []
    for node in customer:
        name = node.get("name")
        for fname in ("schedule.yaml", "api.yaml"):
            rel, path = _seed_path(node, sdir, fname)
            if path is None:
                continue
            for conn in _dict(_dict(_yaml_or_none(path)).get("connections")).values():
                if not (isinstance(conn, dict) and conn.get("driver") == "sql/postgresql"):
                    continue
                m = TARGET_RE.match(conn.get("target")) \
                    if isinstance(conn.get("target"), str) else None
                if m and m.group(1) in names:
                    found.append((name, m.group(1), m.group(4), conn.get("role"), rel))
        for host, database, role, rel in _monitor_connections(node, sdir):
            if host in names:
                found.append((name, host, database, role, rel))
    return list(dict.fromkeys(found))


def overview_tasks(data, sdir, catalog_root=REPO_ROOT, faults=None):
    """[(node, task, source kind, source)] of every scheduled task on a
    customer node (master spec 8.2, 8.4): each job of a scheduler node's
    jobs.yaml (by name); each crontab entry (by its description, else its
    command), a fault's declared line aside; each pg_cron job a composed
    domain's data/cron.sql or a purpose's ddl: schedules (by name)."""
    sdir = Path(sdir)
    customer = overview_customer_nodes(data, sdir, catalog_root)
    names = {n.get("name") for n in customer}
    root = Path(catalog_root)
    found = []
    for node in customer:
        name = node.get("name")
        rel, path = _seed_path(node, sdir, "jobs.yaml")
        if path is not None:
            for job in _dict(_yaml_or_none(path)).get("jobs") or []:
                if isinstance(job, dict) and isinstance(job.get("name"), str):
                    found.append((name, job["name"], "jobs", rel))
        rel, path = _seed_path(node, sdir, "crontab")
        if path is not None:
            skip = [_normal_line(ln) for ln in _fault_lines(data, faults, name, "crontab")]
            for _, at, command, description in crontab_entries(_read_text(path) or ""):
                if _normal_line(f"{at} {command}") in skip:
                    continue
                found.append((name, description or command, "crontab", rel))
    for entry in data.get("domains") or [] if isinstance(data.get("domains"), list) else []:
        did = _dict(entry).get("id")
        if not (isinstance(did, str) and PURPOSE_ID_RE.match(did)):
            continue
        text = _read_text(root / "domains" / did / CRON_FILE)
        if text is None:
            continue
        nodes = list(dict.fromkeys(loc.partition("/")[0]
                                   for _, loc in _domain_entry_locations(entry)))
        for _, job, _, _ in cron_jobs(text):
            if job is not None and len(nodes) == 1 and nodes[0] in names:
                found.append((nodes[0], job, "pg_cron", f"domains/{did}/{CRON_FILE}"))
    for entry in data.get("purposes") or [] if isinstance(data.get("purposes"), list) else []:
        pid = _dict(entry).get("id")
        if not (isinstance(pid, str) and PURPOSE_ID_RE.match(pid)):
            continue
        purpose = _yaml_or_none(root / "purposes" / pid / "purpose.yaml")
        parts = _dict(_dict(entry).get("parts"))
        for part, rel in purpose_ddl(purpose):
            location = parts.get(part)
            text = _read_text(root / "purposes" / pid / rel)
            node = location.partition("/")[0] if isinstance(location, str) else None
            if text is None or node not in names:
                continue
            for _, job, _, _ in cron_jobs(text):
                if job is not None:
                    found.append((node, job, "pg_cron", f"purposes/{pid}/{rel}"))
    return list(dict.fromkeys(found))


def overview_backups(data, sdir, catalog_root=REPO_ROOT, faults=None):
    """[(node, kind, what, source)] of what protects a customer node's data
    that the coverage reads (master spec 8.4): each standby (on its
    primary, `what` the standby's name), each archive_mode = on (`what` the
    setting), each base backup line of a crontab (`what` its command); a
    fault's declared line aside."""
    sdir = Path(sdir)
    customer = overview_customer_nodes(data, sdir, catalog_root)
    names = {n.get("name") for n in customer}
    found = []
    for node in customer:
        name = node.get("name")
        primary = node.get("standby_of")
        if isinstance(primary, str) and primary in names:
            found.append((primary, "standby", name, "scenario.yaml"))
        rel, path = _seed_path(node, sdir, POSTGRESQL_CONF)
        if path is not None:
            skip = [_normal_line(ln) for ln in _fault_lines(data, faults, name, POSTGRESQL_CONF)]
            kept = "\n".join(ln for ln in (_read_text(path) or "").splitlines()
                             if _normal_line(ln.split("#", 1)[0]) not in skip)
            mode = _conf_text_value(read_conf_settings(kept).get("archive_mode"))
            if mode in ("on", "always"):
                found.append((name, "wal-archive", f"archive_mode = {mode}", rel))
        rel, path = _seed_path(node, sdir, "crontab")
        if path is not None:
            for _, at, command, _ in crontab_entries(_read_text(path) or ""):
                if "pg_basebackup" in command:
                    found.append((name, "base-backup", command, rel))
    return found


def overview_databases(data, sdir, catalog_root=REPO_ROOT):
    """[(node, database, source)] of every database of every customer
    database node: its data.databases, and what its data file, its
    domains and its purposes create (node_creates)."""
    sdir = Path(sdir)
    found = []
    for node in overview_customer_nodes(data, sdir, catalog_root):
        if node.get("role") != "database" or node.get("standby_of"):
            continue
        name = node.get("name")
        for db in _dict(node.get("data")).get("databases") or []:
            if isinstance(_dict(db).get("name"), str):
                found.append((name, db["name"], "scenario.yaml"))
        created = node_creates(sdir, data, node, catalog_root)
        for db in sorted(created.databases) if created is not None else []:
            found.append((name, db, created.file or "scenario.yaml"))
    seen, unique = set(), []
    for item in found:
        if item[:2] not in seen:
            seen.add(item[:2])
            unique.append(item)
    return unique


def _overview_required(data):
    """A played scenario listing domains: has a network overview (master
    spec 6.1, 8.4); a fixture exempt, as from the register (spec D434)."""
    return _register_required(data)


def _check_node_overview_keys(data, nodes, required, out):
    """description:, site: and users: on the nodes (master spec 6.1, 6.10):
    their shapes; description: on every customer node of a scenario with an
    overview (`required`, the customer nodes' names)."""
    for node in nodes:
        name = node.get("name")
        p = f"scenario.yaml: nodes[{name}]"
        desc = node.get("description")
        if "description" in node:
            if not (isinstance(desc, str) and desc.strip() and "\n" not in desc.strip()):
                out.append(f"{p}.description: {desc!r} is not one line of text (master spec 6.1)")
        elif name in required:
            out.append(f"{p}.description: missing: every customer node of a scenario with an "
                       "overview has one (master spec 6.1)")
        if "site" in node and not (isinstance(node["site"], str) and node["site"].strip()):
            out.append(f"{p}.site: {node['site']!r} is not a non-empty string: where the node "
                       "stands, or no site: (master spec 6.1)")
        if "users" not in node:
            continue
        users = node["users"]
        if not isinstance(users, list):
            out.append(f"{p}.users: not a list of {{who, database, role}} (may be []; master "
                       "spec 6.1)")
            continue
        for i, user in enumerate(users):
            up = f"{p}.users[{i}]"
            if not isinstance(user, dict):
                out.append(f"{up}: not a mapping {{who, database, role}}")
                continue
            for key in user:
                if key not in USER_KEYS:
                    out.append(f"{up}.{key}: not a key of a user ({', '.join(USER_KEYS)})")
            if not (isinstance(user.get("who"), str) and user["who"].strip()):
                out.append(f"{up}.who: missing or empty: who works on the node")
            for key in ("database", "role"):
                if key in user and not (isinstance(user[key], str) and user[key].strip()):
                    out.append(f"{up}.{key}: {user[key]!r} is not a name")
                elif key in user and node.get("role") != "database":
                    out.append(f"{up}.{key}: only on a database node (the database they work "
                               "in, the role they connect as)")


def _check_network_overview(data, nodes, faults, sdir, catalog_root, out):
    """The network overview (master spec 6.1, 6.10, 8.1 to 8.4; W2 items 3
    to 5): required of a played scenario listing domains:, a fixture
    exempt; when a scenario has one, checked in full: the customer nodes'
    descriptions, the bastion's mapping and the handout, the digests, the
    entries and their coverage, the handout's header, Your access and no
    third party's node named. A miss is a generation error, never a
    fault."""
    sdir = Path(sdir)
    has = _has_overview(data, sdir)
    customer = [n.get("name") for n in overview_customer_nodes(data, sdir, catalog_root)]
    _check_node_overview_keys(data, nodes, set(customer) if has or _overview_required(data)
                              else set(), out)
    if not has:
        if _overview_required(data):
            out.append(f"scenario.yaml: a scenario listing domains: has a network overview: "
                       f"{OVERVIEW_FILE} missing (master spec 6.1, 8.4): generate it with "
                       f"{OVERVIEW_SKILL}")
        return
    why = "(master spec 6.1, 8.4)"
    for node in nodes:
        if node.get("role") != "bastion":
            continue
        p = f"scenario.yaml: nodes[{node.get('name')}].seed_files.{OVERVIEW_SEED_FILE}"
        mapped = _dict(node.get("seed_files")).get(OVERVIEW_SEED_FILE)
        if mapped is None:
            out.append(f"{p}: missing: the scenario has a network overview, but the bastion maps "
                       f"no {OVERVIEW_SEED_FILE} {why}")
        elif mapped != OVERVIEW_HANDOUT:
            out.append(f"{p}: {mapped}, not {OVERVIEW_HANDOUT} {why}")
    hpath = sdir / OVERVIEW_HANDOUT
    if not hpath.is_file():
        out.append(f"{OVERVIEW_HANDOUT}: missing file (the network overview's handout, always "
                   f"present in a scenario that has an overview; generate it with "
                   f"{OVERVIEW_SKILL}) {why}")
    tpath = sdir / OVERVIEW_FILE
    if not tpath.is_file():
        out.append(f"{OVERVIEW_FILE}: missing file (the true overview; generate it with "
                   f"{OVERVIEW_SKILL}) {why}")
        return
    overview = _load_yaml(tpath, OVERVIEW_FILE, out, strict=True)
    if not isinstance(overview, dict):
        if overview is not None:
            out.append(f"{OVERVIEW_FILE}: top level: not a mapping")
        return
    for key in OVERVIEW_TOP_KEYS:
        if key not in overview:
            out.append(f"{OVERVIEW_FILE}: {key}: missing")
    header = overview.get("header")
    if "header" in overview:
        if not isinstance(header, dict):
            out.append(f"{OVERVIEW_FILE}: header: not a mapping of "
                       f"{', '.join(OVERVIEW_HEADER_KEYS)}")
        else:
            for key in OVERVIEW_HEADER_KEYS:
                if not (isinstance(header.get(key), str) and header[key].strip()):
                    out.append(f"{OVERVIEW_FILE}: header.{key}: missing or empty (master spec "
                               "8.1's fixed text, as rendered)")
    _check_overview_digests(overview, data, sdir, catalog_root, out)
    entries = _check_overview_entries(overview, data, nodes, sdir, catalog_root, out)
    _check_overview_coverage(entries, overview, data, sdir, catalog_root, faults, out)
    if hpath.is_file():
        _check_overview_handout(hpath, overview, entries, data, sdir, catalog_root, out)


def _check_overview_digests(overview, data, sdir, catalog_root, out):
    stale = f"stale overview: regenerate with {OVERVIEW_SKILL}"
    listed = overview.get("generated_from")
    if not isinstance(listed, dict):
        if "generated_from" in overview:
            out.append(f"{OVERVIEW_FILE}: generated_from: not a mapping of each input's path to "
                       f"sha256:<hex>: {stale}")
        return
    expected = overview_inputs(data, sdir, catalog_root)
    for rel, path in expected.items():
        if rel not in listed:
            out.append(f"{OVERVIEW_FILE}: generated_from: {rel} not listed, an input of the "
                       f"overview: {stale}")
            continue
        digest = file_digest(path)
        if digest is None:
            out.append(f"{OVERVIEW_FILE}: generated_from: {rel}: the file cannot be read: {stale}")
        elif listed[rel] != digest:
            out.append(f"{OVERVIEW_FILE}: generated_from: {rel} changed since the overview was "
                       f"generated (its digest differs): {stale}")
    for rel in listed:
        if rel not in expected:
            out.append(f"{OVERVIEW_FILE}: generated_from: {rel} is no input of the overview: "
                       f"{stale}")


def _check_overview_entries(overview, data, nodes, sdir, catalog_root, out):
    """Each entry's keys and shapes; the entries per customer node (exactly
    one each; the bastion and the third parties' nodes in none); the access
    mapping; the third-party table. Returns {node: entry}."""
    gen = f"a generation error: regenerate with {OVERVIEW_SKILL}"
    by_name = {n.get("name"): n for n in nodes}
    customer = [n.get("name") for n in overview_customer_nodes(data, sdir, catalog_root)]
    third = third_party_nodes(data, sdir, catalog_root)
    records = overview.get("entries")
    if "entries" in overview and not isinstance(records, list):
        out.append(f"{OVERVIEW_FILE}: entries: not a list")
        records = []
    entries, counts = {}, {}
    for i, entry in enumerate(records or []):
        if not isinstance(entry, dict):
            out.append(f"{OVERVIEW_FILE}: entries[{i}]: not a mapping")
            continue
        name = entry.get("node")
        p = f"{OVERVIEW_FILE}: entries[{name if isinstance(name, str) else i}]"
        for key in OVERVIEW_ENTRY_KEYS:
            if key not in entry:
                out.append(f"{p}.{key}: missing")
        for key in entry:
            if key not in OVERVIEW_ENTRY_KEYS + ("site",):
                out.append(f"{p}.{key}: not a key of an entry")
        if "group" in entry and entry["group"] not in OVERVIEW_GROUPS:
            out.append(f"{p}.group: {entry['group']!r} is not one of {', '.join(OVERVIEW_GROUPS)}")
        for key in OVERVIEW_LIST_FIELDS:
            if key in entry and not isinstance(entry[key], list):
                out.append(f"{p}.{key}: not a list")
        _check_overview_records(entry, p, out)
        if name in by_name and by_name[name].get("role") == "bastion":
            out.append(f"{p}: {name} is the bastion, never an entry (master spec 8.3): {gen}")
            continue
        if name in third:
            out.append(f"{p}: {name} is a third party's node, never an entry (master spec 8.3): "
                       f"{gen}")
            continue
        if name not in by_name:
            out.append(f"{p}: {name!r} is no node of the topology: {gen}")
            continue
        counts[name] = counts.get(name, 0) + 1
        entries[name] = entry
        _check_overview_access(entry, by_name[name], p, out)
    for name in customer:
        if not counts.get(name):
            out.append(f"{OVERVIEW_FILE}: entries: customer node {name} is in no entry (master "
                       f"spec 8.4): {gen}")
        elif counts[name] > 1:
            out.append(f"{OVERVIEW_FILE}: entries: customer node {name} is in {counts[name]} "
                       f"entries; each in exactly one (master spec 8.4): {gen}")
    table = overview.get("third_parties")
    if "third_parties" in overview and not isinstance(table, list):
        out.append(f"{OVERVIEW_FILE}: third_parties: not a list")
        table = []
    ids = set()
    for i, row in enumerate(table or []):
        if not isinstance(row, dict):
            out.append(f"{OVERVIEW_FILE}: third_parties[{i}]: not a mapping")
            continue
        for key in OVERVIEW_THIRD_KEYS:
            if key not in row:
                out.append(f"{OVERVIEW_FILE}: third_parties[{row.get('id', i)}].{key}: missing")
        ids.add(row.get("id"))
    for pid in _third_party_docs(data):
        if pid not in ids:
            out.append(f"{OVERVIEW_FILE}: third_parties: {pid}, a partner with a player_doc, is "
                       f"in no row (master spec 8.3): {gen}")
    return entries


def _check_overview_records(entry, p, out):
    """The record shapes of the list fields the coverage reads (W2 item 3)."""
    shapes = {"databases": ("database",), "fed_and_used_by": ("what",), "uses": ("what",),
              "users": ("who",), "tasks": ("task", "when", "what", "source"),
              "backups": ("kind", "line")}
    for key, required in shapes.items():
        items = entry.get(key)
        for i, item in enumerate(items if isinstance(items, list) else []):
            ip = f"{p}.{key}[{i}]"
            if not isinstance(item, dict):
                out.append(f"{ip}: not a mapping")
                continue
            for k in required:
                if k not in item:
                    out.append(f"{ip}.{k}: missing")
            if key in ("fed_and_used_by", "uses") and not ("node" in item or "partner" in item):
                out.append(f"{ip}: neither node nor partner")
            if key == "tasks" and "source" in item and item["source"] not in TASK_SOURCES:
                out.append(f"{ip}.source: {item['source']!r} is not one of "
                           f"{', '.join(TASK_SOURCES)}")
            if key == "backups" and "kind" in item and item["kind"] not in BACKUP_KINDS:
                out.append(f"{ip}.kind: {item['kind']!r} is not one of {', '.join(BACKUP_KINDS)}")


def _check_overview_access(entry, node, p, out):
    """Your access (master spec 8.3, never a deviation): the write policy's
    word first; a report-only node's write overrides named."""
    access = entry.get("access")
    word = OVERVIEW_ACCESS.get(node.get("write_policy"))
    if word is None or "access" not in entry:
        return
    text = access if isinstance(access, str) else ""
    first = re.split(r"[;,(\s]", text.strip(), maxsplit=1)[0] if text.strip() else ""
    missing = [o for o in node.get("write_overrides") or []
               if isinstance(o, str) and o not in text] \
        if node.get("write_policy") == "report-only" else []
    if first != word or missing:
        extra = f"; write: {', '.join(missing)}" if missing else ""
        out.append(f"{p}.access: {access!r} is not the write policy's {word}{extra} (master spec "
                   f"8.3: never a deviation): a generation error: regenerate with "
                   f"{OVERVIEW_SKILL}")


def _check_overview_coverage(entries, overview, data, sdir, catalog_root, faults, out):
    """Coverage (master spec 8.4; W2 item 5): every database connection under
    its target's fed_and_used_by; every task under its node's tasks; every
    standby, archive_mode = on and base backup line under some backups;
    every database of every database node under its databases."""
    gen = f"a generation error: regenerate with {OVERVIEW_SKILL}"
    rule = f"(master spec 8.4): {gen}"

    def items(name, key):
        value = _dict(entries.get(name)).get(key)
        return [i for i in value if isinstance(i, dict)] if isinstance(value, list) else []

    for node, target, database, role, source in overview_connections(data, sdir, catalog_root):
        if target not in entries:
            continue                         # reported as a customer node in no entry
        if not any(i.get("node") == node and i.get("database") == database
                   and (role is None or i.get("role") == role)
                   for i in items(target, "fed_and_used_by")):
            as_role = f" as {role}" if role else ""
            out.append(f"{OVERVIEW_FILE}: {node} -> {target}/{database}{as_role} ({source}) is "
                       f"under no entry's fed_and_used_by {rule}")
    for node, task, _, source in overview_tasks(data, sdir, catalog_root, faults):
        if node in entries and not any(i.get("task") == task for i in items(node, "tasks")):
            out.append(f"{OVERVIEW_FILE}: {task} ({source}) is under no entry's tasks {rule}")
    every = [i for name in entries for i in items(name, "backups")]
    for node, kind, what, source in overview_backups(data, sdir, catalog_root, faults):
        if node not in entries:
            continue
        if kind == "standby":
            if not any(i.get("kind") == "standby" and what in str(i.get("line"))
                       for i in every):
                out.append(f"{OVERVIEW_FILE}: {node}: the standby {what} (standby_of) is under "
                           f"no entry's backups {rule}")
        elif not any(i.get("kind") == kind for i in items(node, "backups")):
            shown = what if kind == "wal-archive" else f'base backup line "{what}"'
            out.append(f"{OVERVIEW_FILE}: {node}: {shown} ({source}) is under no entry's "
                       f"backups {rule}")
    for node, database, source in overview_databases(data, sdir, catalog_root):
        if node in entries and not any(i.get("database") == database
                                       for i in items(node, "databases")):
            out.append(f"{OVERVIEW_FILE}: {node}: database {database} ({source}) is under no "
                       f"entry's databases {rule}")


def _handout_sections(text):
    """{node: [its lines]} of the handout's `### <node>` sections, and the
    lines before the first `## ` heading (the header block)."""
    header, sections, current = [], {}, None
    seen_h2 = False
    for line in text.splitlines():
        m = _HEADING_RE.match(line)
        if m and len(m.group(1)) == 2:
            seen_h2, current = True, None
            continue
        if m and len(m.group(1)) == 3:
            current = m.group(2).strip().strip("`")
            sections.setdefault(current, [])
            continue
        if not seen_h2:
            header.append(line)
        elif current is not None:
            sections[current].append(line)
    return header, sections


def _check_overview_handout(hpath, overview, entries, data, sdir, catalog_root, out):
    """The handout (master spec 8.3, 8.4; W2 items 4 and 5): no third
    party's node named; the header and each entry's Your access equal to
    the true overview's, text for text."""
    text = _read_text(hpath)
    if text is None:
        out.append(f"{OVERVIEW_HANDOUT}: cannot be read")
        return
    for name in sorted(third_party_nodes(data, sdir, catalog_root)):
        if re.search(rf"(?<![A-Za-z0-9_.-]){re.escape(name)}(?![A-Za-z0-9_-])", text):
            out.append(f"{OVERVIEW_HANDOUT}: names {name}, a third party's node (master spec "
                       "8.3)")
    header, sections = _handout_sections(text)
    if isinstance(overview.get("header"), dict):
        shown = [ln.strip() for ln in header if ln.strip()]
        if shown != overview_header_lines(overview["header"]):
            out.append(f"{OVERVIEW_HANDOUT}: the header differs from the true overview's "
                       "(master spec 8.1: never a deviation)")
    for name, lines in sections.items():
        entry = entries.get(name)
        if entry is None or not isinstance(entry.get("access"), str):
            continue
        for line in lines:
            m = _ACCESS_BULLET_RE.match(line)
            if m and m.group(1) != entry["access"]:
                out.append(f'{OVERVIEW_HANDOUT}: {name}: Your access reads "{m.group(1)}", not '
                           f'the true overview\'s "{entry["access"]}" (master spec 8.3: never a '
                           "deviation)")


def _is_overview_fault(fault_data):
    """A network-overview fault: a seed-file change of the bastion's
    network-overview.md (master spec 6.3)."""
    changes = _dict(fault_data.get("injection")).get("seed_changes")
    return any(isinstance(c, dict) and c.get("file") == OVERVIEW_SEED_FILE
               for c in changes) if isinstance(changes, list) else False


def _check_overview_diff(entry, fault, out):
    """overview_diff: (master spec 6.2): exactly on a network-overview
    fault's instance, a non-empty list of {node, field, true, handed_out},
    field one of 6.2's, never access nor the header, never an {absent:
    true} item; an entry item's true or handed_out `absent`."""
    p = f"gm/answer-key.yaml: instances[{entry.get('instance')}].overview_diff"
    overview = _is_overview_fault(fault.data)
    if "overview_diff" not in entry:
        if overview:
            out.append(f"{p}: missing (fault {fault.id} is a network-overview fault: the node, "
                       "the field, the true value and the value handed out; master spec 6.2)")
        return
    if not overview:
        out.append(f"{p}: fault {fault.id} is no network-overview fault (a seed-file change of "
                   f"the bastion's {OVERVIEW_SEED_FILE}; master spec 6.3), so its instance takes "
                   "no overview_diff")
    diff = entry["overview_diff"]
    if not (isinstance(diff, list) and diff):
        out.append(f"{p}: not a non-empty list of items {{node, field, true, handed_out}} "
                   "(master spec 6.2)")
        return
    for i, item in enumerate(diff):
        ip = f"{p}[{i}]"
        if not isinstance(item, dict):
            out.append(f"{ip}: not a mapping (node, field, true, handed_out)")
            continue
        keys = _register_diff_keys(item)
        if keys.count("true") > 1:
            out.append(f"{ip}: true twice, as YAML's boolean key and as \"true\": write one "
                       "(spec D353)")
        if "absent" in keys:
            out.append(f"{ip}: {{absent: ...}} is no item of an overview_diff: the page is never "
                       "absent (master spec 6.2)")
            continue
        for key in OVERVIEW_DIFF_KEYS:
            if key not in keys:
                out.append(f"{ip}.{key}: missing")
        for key in keys:
            if key not in OVERVIEW_DIFF_KEYS:
                out.append(f"{ip}.{key}: not a key of an overview_diff item "
                           f"({', '.join(OVERVIEW_DIFF_KEYS)})")
        if not (isinstance(item.get("node"), str) and item["node"].strip()):
            if "node" in item:
                out.append(f"{ip}.node: {item['node']!r} is not a node's name")
        field_ = item.get("field")
        if field_ in ("access", "header"):
            out.append(f"{ip}.field: {field_} is never a field of an overview_diff: Your access "
                       "and the header are the game's rule, never a deviation (master spec 6.2, "
                       "8.1, 8.3)")
        elif "field" in item and field_ not in OVERVIEW_DIFF_FIELDS:
            out.append(f"{ip}.field: {field_!r} is not one of {', '.join(OVERVIEW_DIFF_FIELDS)}")
        elif field_ == "entry" and OVERVIEW_ABSENT not in (register_diff_true(item),
                                                           item.get("handed_out")):
            out.append(f"{ip}: field entry (a whole entry missing or invented): its true or "
                       f"handed_out is {OVERVIEW_ABSENT} (master spec 6.2)")


def check_domain_overview(domain_dir, data, base, label, out):
    """A domain's overview fragment (master spec 6.5, 6.9; W1 item 6):
    declared, present, shaped, and covering every login role its schema
    files create and every job its customer producers' jobs.yaml and its
    data/cron.sql give."""
    rel = data.get("overview")
    if rel is None:
        out.append(f"{label}: overview: missing: every domain declares its overview fragment, "
                   f"{OVERVIEW_FRAGMENT} (master spec 6.5)")
        return
    path = _inside(domain_dir, rel) if isinstance(rel, str) else None
    if path is None or not path.is_file():
        return                               # reported with the domain's files
    shown = _rel(path, base)
    content = _load_yaml(path, shown, out, strict=True)
    if content is None:
        return
    if not isinstance(content, dict):
        out.append(f"{shown}: top level: not a mapping (roles, jobs)")
        return
    named = {}
    for key, fields in (("roles", DOMAIN_OVERVIEW_ROLE_KEYS), ("jobs", DOMAIN_OVERVIEW_JOB_KEYS)):
        items = content.get(key)
        if not isinstance(items, list):
            out.append(f"{shown}: {key}: {'missing' if key not in content else 'not a list'} "
                       "(may be [])")
            items = []
        named[key] = set()
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                out.append(f"{shown}: {key}[{i}]: not a mapping ({', '.join(fields)})")
                continue
            for f in fields:
                value = item.get(f)
                if not (isinstance(value, str) and value.strip() and "\n" not in value.strip()):
                    out.append(f"{shown}: {key}[{i}].{f}: missing or not one line")
            named[key].add(item.get(fields[0]))
    for _, schema in _domain_schema_files(domain_dir, data):
        text = _read_text(schema) if schema is not None else None
        if text is None:
            continue
        for role in data_file_creates(text, _rel(schema, base)).logins:
            if role not in named["roles"]:
                out.append(f"{shown}: roles: {role} missing, a login role the domain creates "
                           f"({_rel(schema, base)}) (master spec 6.5)")
    producers = data.get("producers")
    folder = _inside(domain_dir, producers) if isinstance(producers, str) else None
    jobs = []
    if folder is not None and folder.is_dir():
        for jobs_file in sorted(folder.glob("*/jobs.yaml")):
            if jobs_file.parent.name in ("api", "partners"):
                continue
            for job in _dict(_yaml_or_none(jobs_file)).get("jobs") or []:
                if isinstance(job, dict) and isinstance(job.get("name"), str):
                    jobs.append((job["name"], _rel(jobs_file, base)))
    cron = domain_dir / CRON_FILE
    for _, job, _, _ in cron_jobs(_read_text(cron) or "") if cron.is_file() else []:
        if job is not None:
            jobs.append((job, _rel(cron, base)))
    for job, source in dict.fromkeys(jobs):
        if job not in named["jobs"]:
            out.append(f"{shown}: jobs: {job} missing, a job the domain creates ({source}) "
                       "(master spec 6.5)")


# --- the accessors (W1 item 4): parse, never check; never raise on a checked
# --- scenario; frozen records ---

@dataclass(frozen=True)
class Admitted:
    """An incident a partner admits on its status page (master spec 7.6)."""
    instance: str
    by: str                         # the third party's id
    partner: str                    # its name
    anchor: object                  # its player_doc's fragment, after #; None without one
    title: str
    text: str
    start: str                      # from, as written: T0 or handover-<N>h
    end: object                     # until, as written; None without until
    start_before: object            # seconds before hand-over; None for T0
    end_before: object              # seconds before hand-over; None without until


def admitted_incidents(scenario):
    """One Admitted per fault instance carrying `admitted:`, in
    fault_instances order. The UTC instants and the filter to planted
    instances are render's (master spec 7.6)."""
    parties = {e.get("id"): e for e in scenario.data.get("third_parties") or []
               if isinstance(e, dict)}
    found = []
    for inst in scenario.data.get("fault_instances") or []:
        admitted = inst.get("admitted") if isinstance(inst, dict) else None
        if not isinstance(admitted, dict):
            continue
        party = _dict(parties.get(admitted.get("by")))
        doc = str(party.get("player_doc") or "")
        end = admitted.get("until")
        found.append(Admitted(
            instance=inst.get("id"), by=admitted.get("by"), partner=party.get("name"),
            anchor=doc.partition("#")[2] if "#" in doc else None,
            title=admitted.get("title"), text=admitted.get("text"),
            start=admitted.get("from"), end=end,
            start_before=moment_before(admitted.get("from")),
            end_before=moment_before(end) if end is not None else None))
    return tuple(found)


@dataclass(frozen=True)
class FakeAging:
    """A fault's aging.fake (master spec 6.3, 9.5)."""
    support: str                    # supported | tail-only | real-only
    reason: str
    tail_minimum: object            # seconds, or None
    tail_covers: tuple              # "HH:MM" scenario-time strings
    plant_in: str                   # any | tail
    emulate: tuple                  # what the fill imitates


def fault_fake_aging(fault_data):
    """The fault's FakeAging, or None without aging.fake (not assessed)."""
    fake = _dict(fault_data.get("aging")).get("fake")
    if not isinstance(fake, dict):
        return None
    try:
        tail = parse_duration(fake["tail_minimum"]) if "tail_minimum" in fake else None
    except ValueError:
        tail = None
    covers = fake.get("tail_covers")
    emulate = _dict(fake.get("fill")).get("emulate")
    return FakeAging(support=fake.get("support"), reason=fake.get("reason"),
                     tail_minimum=tail,
                     tail_covers=tuple(covers) if isinstance(covers, list) else (),
                     plant_in=fake.get("plant_in", "any"),
                     emulate=tuple(emulate) if isinstance(emulate, list) else ())


@dataclass(frozen=True)
class HistoryEntry:
    """An entry of a fault's history signature (master spec 6.3, 6.9)."""
    kind: str
    fields: dict                    # every key but kind and suppressed_by, as written
    suppressed_by: tuple            # fault ids


def fault_history(fault_data):
    """The fault's history signature as written (placeholders unresolved),
    a tuple of HistoryEntry, or None without history:."""
    entries = fault_data.get("history")
    if not isinstance(entries, list):
        return None
    found = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        suppressed = entry.get(SUPPRESSED_BY)
        found.append(HistoryEntry(
            kind=entry.get("kind"),
            fields={k: v for k, v in entry.items() if k not in ("kind", SUPPRESSED_BY)},
            suppressed_by=tuple(suppressed) if isinstance(suppressed, list) else ()))
    return tuple(found)


def _resolved(value, values):
    if isinstance(value, str):
        return resolve_placeholders(value, values)
    if isinstance(value, dict):
        return {k: _resolved(v, values) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolved(v, values) for v in value]
    return value


def instance_history(scenario, iid):
    """The history signature of fault instance `iid` of a checked scenario:
    fault_history's entries with every {NAME} replaced from the instance's
    parameters, else their defaults, and {INSTANCE_NODE} by its node:;
    suppressed_by kept as data (it depends on the selection). None without
    history:. KeyError for an instance the scenario does not have."""
    fault = scenario.faults[iid]
    inst = next(i for i in scenario.data.get("fault_instances") or []
                if isinstance(i, dict) and i.get("id") == iid)
    entries = fault_history(fault.data)
    if entries is None:
        return None
    values = dict(instance_values(fault.data, inst), **{INSTANCE_NODE: inst.get("node")})
    return tuple(HistoryEntry(kind=e.kind, fields=_resolved(e.fields, values),
                              suppressed_by=e.suppressed_by) for e in entries)


# --- v1.1: Fogbank Cloud's servers (master spec 6.3 to 6.6, 7.4, 7.5, 10;
# --- build plan chunk 1, capture W1: the scenario and node provider: keys) ---

PROVIDER_KINDS = ("vm", "managed-db")
MANAGED_DB = "managed-db"
MANAGED_DB_BRICK = "postgres"
MANAGED_DB_SINCE = "0.6.0"          # the postgres brick's first version with the managed mode
MANAGED_DB_ROLE = "database"
MANAGED_DB_POLICIES = ("fixable", "report-only")
STORAGE_CLASSES = ("standard",)     # the one class of v1.1 (master spec 6.4)
CRONTAB_SEED = "crontab"
# The modifiable list (master spec 7.4): each name, each prefix (autovacuum
# and every autovacuum_* setting), the settings of an enabled extension.
MODIFIABLE_SETTINGS = (
    "shared_buffers", "effective_cache_size", "work_mem", "maintenance_work_mem",
    "hash_mem_multiplier", "max_parallel_workers_per_gather", "random_page_cost",
    "effective_io_concurrency", "default_statistics_target",
    "checkpoint_timeout", "checkpoint_completion_target", "max_wal_size", "min_wal_size",
    "wal_buffers", "autovacuum",
    # the user-settable allowlist of 7.3
    "log_min_duration_statement", "log_statement", "log_lock_waits", "log_temp_files",
    "log_min_messages", "deadlock_timeout", "track_io_timing", "temp_file_limit",
    "session_replication_role", "lc_messages",
    "log_checkpoints", "log_connections", "log_disconnections", "log_autovacuum_min_duration",
    "log_line_prefix",
    "max_connections", "idle_in_transaction_session_timeout", "statement_timeout",
    "lock_timeout", "shared_preload_libraries",
    # v1.3: the replication switch and the slot bounds (capture W1 §1.3)
    "fogbank.logical_replication", "max_slot_wal_keep_size", "idle_replication_slot_timeout",
    # v1.4: function statistics (a superuser setting: the parameter set is its only way)
    "track_functions")
MODIFIABLE_PREFIXES = ("autovacuum_",)
# An extension's settings, modifiable once it is enabled: {prefix: what enables it}.
# No cron.*: pg_cron is off the allowlist in v1.1 (master spec 7.4, 7.5; spec D689).
EXTENSION_SETTINGS = {"pg_stat_statements.": "pg_stat_statements", "pgaudit.": "pgaudit",
                      "auto_explain.": "auto_explain", "plpgsql_check.": "plpgsql_check"}
# pg_cron's three stay closed should it return to the allowlist (spec D690).
NEVER_MODIFIABLE = (
    "archive_command", "restore_command", "archive_library", "ssl_passphrase_command",
    "log_directory", "data_directory", "hba_file", "config_file", "dynamic_library_path",
    "session_preload_libraries", "local_preload_libraries", "allow_alter_system",
    "cron.database_name", "cron.use_background_workers", "cron.enable_superuser_jobs")
PRELOAD_LIBRARIES = ("pg_stat_statements", "pgaudit", "auto_explain", "plpgsql_check")
EXTENSION_ALLOWLIST = ("pg_stat_statements", "pgaudit", "pg_buffercache", "pgstattuple",
                       "pg_prewarm", "plpgsql_check")
# The static settings of the modifiable list: context postmaster in
# pg_settings, applied only by a reboot (master spec 7.4, PostgreSQL 19).
STATIC_SETTINGS = (
    "shared_buffers", "wal_buffers", "max_connections", "shared_preload_libraries",
    "autovacuum_freeze_max_age", "autovacuum_multixact_freeze_max_age",
    "autovacuum_worker_slots", "pg_stat_statements.max", "cron.host", "cron.max_running_jobs",
    "cron.log_run", "cron.log_statement", "cron.timezone", "cron.enable_superuser_jobs",
    "fogbank.logical_replication")

# --- v1.3: the replication settings and the two log rules (v1.3 master spec
# 6.1, 6.4; capture W1 §1.3). The loader and the provider's set-param (chunk 3)
# call the same functions, so they never disagree.
REPLICATION_SWITCH = "fogbank.logical_replication"
SLOT_KEEP_SIZE = "max_slot_wal_keep_size"
SLOT_IDLE_TIMEOUT = "idle_replication_slot_timeout"
SLOT_IDLE_TIMEOUT_SINCE = "18"      # the first engine that has it
LOG_LEVELS = ("debug5", "debug4", "debug3", "debug2", "debug1", "info", "notice",
              "warning", "error", "log", "fatal", "panic")   # log_min_messages' order
LOG_MIN_MESSAGES_BOUND = "log"
DEFAULT_LOG_LINE_PREFIX = "%m [%p]: user=%u,db=%d,app=%a,client=%h "   # chunk 3 writes it
_SLOT_KEEP_MIN = "64MB"
_SLOT_SIZE_UNITS = ("kB", "MB", "GB", "TB")
_SLOT_TIME_UNITS = ("s", "min", "h", "d")
_SLOT_IDLE_MIN, _SLOT_IDLE_MAX = "1h", "7d"
_LOG_ESCAPE_RE = re.compile(r"%(%|-?[0-9]*([A-Za-z]))")


def _engine_key(engine):
    parts = str(engine).split(".")
    return tuple(int(p) for p in parts) if all(p.isdigit() for p in parts) else None


def switch_on(value):
    """Whether a value of the replication switch reads on (a YAML boolean, or
    on/off written)."""
    if isinstance(value, bool):
        return value
    return isinstance(value, str) and value.strip().strip("'\"").strip().lower() == "on"


def replication_setting_problem(setting, value, engine, storage):
    """Why a value of the replication switch or a slot bound lies outside the
    provider's envelope (capture W1 §1.3), or None; None for any other
    setting. `engine` is the node's engine id, `storage` its
    provider.storage.size as written."""
    if setting == REPLICATION_SWITCH:
        if isinstance(value, bool) or (isinstance(value, str) and value.strip().strip("'\"")
                                       .strip().lower() in ("on", "off")):
            return None
        return "is not on or off"
    if setting == SLOT_KEEP_SIZE:
        kind, amount = pg_value(value)
        if kind == "num" and amount == -1:
            return "is -1 (unlimited), which the provider refuses"
        unit = re.fullmatch(r"\s*-?[0-9.]+\s*([A-Za-z]+)\s*", str(value).strip("'\""))
        if isinstance(value, bool) or kind != "memory" or unit is None \
                or unit.group(1) not in _SLOT_SIZE_UNITS:
            return "is not a size with a unit (64MB, 4GB)"
        if amount < pg_value(_SLOT_KEEP_MIN)[1]:
            return f"lies below the envelope's min {_SLOT_KEEP_MIN}"
        try:
            allocated = parse_size(storage) if storage is not None else None
        except ValueError:
            allocated = None
        if allocated is not None and amount > allocated:
            return f"lies above the server's allocated storage {storage}"
        return None
    if setting == SLOT_IDLE_TIMEOUT:
        key = _engine_key(engine) if engine is not None else None
        if key is not None and key < _engine_key(SLOT_IDLE_TIMEOUT_SINCE):
            return f"does not exist on engine {engine} (from {SLOT_IDLE_TIMEOUT_SINCE})"
        kind, amount = pg_value(value)
        unit = re.fullmatch(r"\s*-?[0-9.]+\s*([A-Za-z]+)\s*", str(value).strip("'\""))
        if isinstance(value, bool) or kind != "time" or unit is None \
                or unit.group(1) not in _SLOT_TIME_UNITS:
            return "is not a time with a unit (1h, 1d)"
        if amount < pg_value(_SLOT_IDLE_MIN)[1]:
            return f"lies below the envelope's min {_SLOT_IDLE_MIN}"
        if amount > pg_value(_SLOT_IDLE_MAX)[1]:
            return f"lies above the envelope's max {_SLOT_IDLE_MAX}"
        return None
    return None


def log_prefix_problem(value):
    """Why a log_line_prefix keeps no timestamp (%m or %t) or no user (%u)
    (v1.3 master spec 6.4; capture W1 §1.3), or None."""
    letters = {m.group(2) for m in _LOG_ESCAPE_RE.finditer(str(value)) if m.group(2)}
    stamp, user = bool(letters & {"m", "t"}), "u" in letters
    if stamp and user:
        return None
    if user:
        return "keeps no timestamp (%m or %t)"
    if stamp:
        return "keeps no user (%u)"
    return "keeps neither a timestamp (%m or %t) nor the user (%u)"


def log_min_messages_problem(value):
    """Why a log_min_messages would drop LOG lines (above log) or is not a
    level (capture W1 §1.3), or None. Every entry of a comma-separated list
    is read, a `<process type>:` prefix stripped."""
    bound = LOG_LEVELS.index(LOG_MIN_MESSAGES_BOUND)
    text = str(value).strip().strip("'\"")
    for entry in text.split(","):
        word = entry.rpartition(":")[2].strip().lower()
        if word not in LOG_LEVELS:
            return f"{word} is not a log level"
        if LOG_LEVELS.index(word) > bound:
            return f"{text} is above log"
    return None


def server_types():
    """{name: fogbank.Type} of every type of the ladder (master spec 6.3;
    capture W1: fogbank.ladder())."""
    return fogbank.ladder()


def is_formula(value):
    """Whether a parameter-set value is a formula of the type (`{memory}/4`)."""
    return fogbank.is_formula(value)


def server_resources(node, brick_data, ratio=DEFAULT_RESERVATION_RATIO):
    """A server's derived resources (master spec 6.5): limits the type's CPU
    and memory, absolute; reservations the limits times the reservation
    ratio; reservations.disk the brick's footprint, what the node really
    writes at rest (fit adds the growth over the aging), never the
    allocation. None for a node that is no server or names no type."""
    stype = server_types().get(_dict(node.get("provider")).get("type"))
    if stype is None:
        return None
    disk = _dict(_dict(brick_data.get("footprint")).get("reservations")).get("disk")
    return {"limits": {"cpu": stype.cpu, "memory": f"{stype.memory_mib}M"},
            "reservations": {"cpu": stype.cpu * ratio,
                             "memory": f"{int(stype.memory_mib * ratio)}M",
                             "disk": disk}}


def is_server(node):
    """Whether a node is a Fogbank server: it declares provider: (master
    spec 6.6)."""
    return isinstance(node, dict) and "provider" in node


def _version_key(version):
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)", str(version))
    return tuple(int(g) for g in m.groups()) if m else None


def _check_servers(data, nodes, bricks, faults, sdir, catalog_root, ratio, out):
    """The scenario-level provider: block and each server's provider: (master
    spec 10.1, 10.4); then each server's derived resources:, which the rest
    of the checks (designed_for) and gmctl read as a node's own."""
    label = "scenario.yaml"
    servers = [n.get("name") for n in nodes if is_server(n)]
    if servers and "provider" not in data:
        out.append(f"{label}: provider: missing (nodes {', '.join(map(str, servers))} are "
                   "servers; master spec 10.1)")
    elif "provider" in data and not servers:
        out.append(f"{label}: provider: no node is a server (no node declares provider:), so "
                   "the scenario has no provider block (master spec 10.4)")
    _check_provider_block(data.get("provider"), out)
    third = third_party_nodes(data, sdir, catalog_root)
    for node in nodes:
        name = node.get("name")
        p = f"nodes[{name}]"
        if not is_server(node):
            if "resources" not in node:
                out.append(f"{label}: {p}.resources: missing")
            continue
        if "resources" in node:
            out.append(f"{label}: {p}: both provider: and resources: (a server's resources "
                       "derive from its type; master spec 6.5, 10.4)")
        provider = node.get("provider")
        if not isinstance(provider, dict):
            continue                     # reported against the template
        brick = bricks.get(name)
        if node.get("role") == "bastion" or (brick is not None and brick.id == "bastion"):
            out.append(f"{label}: {p}.provider: the bastion is never a server (master spec 6.6)")
            continue
        if name in third:
            out.append(f"{label}: {p}.provider: a third party's node is never a server (master "
                       "spec 6.6)")
            continue
        if node.get("write_policy") == "no-access":
            out.append(f"{label}: {p}.provider: a no-access node is never a server (master spec "
                       "6.6)")
            continue
        kind = provider.get("kind")
        if kind is not None and kind not in PROVIDER_KINDS:
            out.append(f"{label}: {p}.provider.kind: {kind} is not {' or '.join(PROVIDER_KINDS)}")
        elif kind == MANAGED_DB:
            _check_managed_db(node, brick, p, out)
        else:
            for key in ("parameters", "extensions"):
                if key in provider:
                    out.append(f"{label}: {p}.provider.{key}: on a managed-db server only (this "
                               f"one is {kind})")
        stype = server_types().get(provider.get("type"))
        if "type" in provider and stype is None:
            out.append(f"{label}: {p}.provider.type: {provider['type']!r} is not a type of the "
                       f"ladder ({', '.join(server_types())}; master spec 6.3)")
        storage = _dict(provider.get("storage"))
        if "size" in storage:
            try:
                parse_size(storage["size"])
            except ValueError as exc:
                out.append(f"{label}: {p}.provider.storage.size: {exc}")
        if "class" in storage and storage["class"] not in STORAGE_CLASSES:
            out.append(f"{label}: {p}.provider.storage.class: {storage['class']} is not "
                       f"{' or '.join(STORAGE_CLASSES)} (the one class of v1.1)")
        if kind == MANAGED_DB:
            planted = _provider_planted_settings(data, name, faults)
            _check_parameter_set(node, provider, stype, planted, p, out,
                                 engine=brick.engine if brick is not None else None)
            _check_extensions(provider, p, out)
        if brick is not None and "resources" not in node:
            derived = server_resources(node, brick.data, ratio)
            if derived is not None:
                node["resources"] = derived


def _check_provider_block(block, out):
    """The scenario-level provider: (master spec 10.1): a positive monthly
    budget and price scale, a period start that is a date."""
    label = "scenario.yaml"
    if not isinstance(block, dict):
        return
    monthly = _dict(block.get("budget")).get("monthly")
    if monthly is not None and not (_is_number(monthly) and monthly > 0):
        out.append(f"{label}: provider.budget.monthly: {monthly!r} is not a positive number")
    if "price_scale" in block and not (_is_number(block["price_scale"])
                                       and block["price_scale"] > 0):
        out.append(f"{label}: provider.price_scale: {block['price_scale']!r} is not a positive "
                   "number")
    start = block.get("period_start")
    if start is not None and not isinstance(start, datetime.date):
        try:
            datetime.date.fromisoformat(str(start))
        except ValueError:
            out.append(f"{label}: provider.period_start: {start!r} is not a date (YYYY-MM-DD)")


def _check_managed_db(node, brick, p, out):
    """A managed-db server (master spec 7.2, 10.4): a postgres node at 0.6.0
    or later, of role database, never a standby; its seed files kept and
    rendered read-only, so no crontab and no write_overrides; fixable or
    report-only."""
    label = "scenario.yaml"
    if brick is not None and (brick.id != MANAGED_DB_BRICK or _version_key(brick.version) is None
                              or _version_key(brick.version) < _version_key(MANAGED_DB_SINCE)):
        out.append(f"{label}: {p}.provider.kind: managed-db on {brick.id} {brick.version}, but "
                   f"only a {MANAGED_DB_BRICK} node at {MANAGED_DB_SINCE} or later has the "
                   "managed mode (master spec 7.2)")
    elif brick is not None and has_engines(brick.data) \
            and _dict(brick.engine_entry).get("managed") is not True:
        out.append(f"{label}: {p}.provider.kind: managed-db on engine {brick.engine} of "
                   f"{brick.id} {brick.version}, which has no managed mode (its engines: entry "
                   "sets no managed: true; v1.2 master spec 5.2)")
    if node.get("role") != MANAGED_DB_ROLE:
        out.append(f"{label}: {p}.provider.kind: managed-db on a node of role {node.get('role')} "
                   f"(only role {MANAGED_DB_ROLE})")
    if node.get("standby_of") is not None:
        out.append(f"{label}: {p}.provider.kind: managed-db on a standby (standby_of "
                   f"{node['standby_of']}): a replica is never a server in v1.1")
    if node.get("write_policy") not in MANAGED_DB_POLICIES:
        out.append(f"{label}: {p}.write_policy: {node.get('write_policy')}, but a managed-db "
                   f"server is {' or '.join(MANAGED_DB_POLICIES)}")
    if CRONTAB_SEED in _dict(node.get("seed_files")):
        out.append(f"{label}: {p}.seed_files.{CRONTAB_SEED}: a managed-db server has no crontab "
                   "(its jobs are pg_cron's; master spec 7.2)")
    if "write_overrides" in node:
        out.append(f"{label}: {p}.write_overrides: a managed-db server's files are the "
                   "provider's, rendered read-only, with no player account on it (master spec "
                   "7.2)")


def _provider_planted_settings(data, name, faults):
    """The settings a provider fault instance on node `name` plants (its
    `setting` parameter): their values may lie outside the knob envelope."""
    planted = set()
    for inst in data.get("fault_instances") or []:
        fault = faults.get(_dict(inst).get("id"))
        if fault is None or inst.get("node") != name \
                or _dict(fault.data.get("injection")).get("kind") != PROVIDER_KIND:
            continue
        setting = instance_values(fault.data, inst).get("SETTING")
        if isinstance(setting, str):
            planted.add(setting)
    return planted


def _extension_enabled(setting, provider):
    """Whether the extension a setting belongs to is enabled on the server:
    listed in extensions, or preloaded (auto_explain is a library only)."""
    for prefix, ext in EXTENSION_SETTINGS.items():
        if setting.startswith(prefix):
            return ext in _preloaded(provider) or ext in (provider.get("extensions") or [])
    return False


def _preloaded(provider):
    params = _dict(provider.get("parameters"))
    libs = set()
    for section in ("set", "pending"):
        value = _dict(params.get(section)).get("shared_preload_libraries")
        if isinstance(value, str):
            libs |= {lib.strip() for lib in value.split(",") if lib.strip()}
    return libs


def modifiable_setting(setting, provider):
    """Whether a setting is on the modifiable list (master spec 7.4) for a
    server's provider: block."""
    if not isinstance(setting, str) or setting in NEVER_MODIFIABLE:
        return False
    return setting in MODIFIABLE_SETTINGS \
        or setting.startswith(MODIFIABLE_PREFIXES) or _extension_enabled(setting, provider)


def _check_parameter_set(node, provider, stype, planted, p, out, engine=None):
    """A managed-db server's parameters (master spec 7.4, 10.4): each setting
    modifiable, a formula in the grammar, each value computed for the type
    within the node's knob envelope (unless a provider fault instance plants
    it), pending settings static only; v1.3's switch and slot bounds within
    the provider's envelopes, log_line_prefix keeping who and when,
    log_min_messages at most log while the switch is on (capture W1 §1.2)."""
    label = "scenario.yaml"
    params = provider.get("parameters")
    if params is None:
        return
    if not isinstance(params, dict):
        out.append(f"{label}: {p}.provider.parameters: not a map of set and pending")
        return
    knobs = {k.get("setting"): k for k in node.get("knobs") or [] if isinstance(k, dict)}
    storage = _dict(provider.get("storage")).get("size")
    replicating = parameter_set_switch_on(provider)
    for section in ("set", "pending"):
        values = params.get(section)
        if values is None:
            continue
        sp = f"{p}.provider.parameters.{section}"
        if not isinstance(values, dict):
            out.append(f"{label}: {sp}: not a map of setting -> value or formula")
            continue
        for setting, value in values.items():
            vp = f"{sp}.{setting}"
            if not modifiable_setting(setting, provider):
                out.append(f"{label}: {vp}: not modifiable (not on the modifiable list of "
                           "master spec 7.4)")
                continue
            if section == "pending" and setting not in STATIC_SETTINGS:
                out.append(f"{label}: {vp}: a dynamic setting; pending names static settings "
                           "only (master spec 10.1)")
            problem = replication_setting_problem(setting, value, engine, storage)
            if problem:
                out.append(f"{label}: {vp}: {value} {problem} (the provider's envelope; v1.3 "
                           "master spec 6.1)")
            if setting == "log_line_prefix":
                problem = log_prefix_problem(value)
                if problem:
                    out.append(f"{label}: {vp}: {value!r} {problem} (a managed server's log "
                               "says who and when; v1.3 master spec 6.4)")
            if setting == "log_min_messages" and section == "set" and replicating:
                problem = log_min_messages_problem(value)
                if problem:
                    out.append(f"{label}: {vp}: {problem}: with the replication switch on, the "
                               "walsender commands' LOG lines must reach the log (v1.3 master "
                               "spec 6.4)")
            if setting == "shared_preload_libraries":
                libs = [lib.strip() for lib in str(value).split(",") if lib.strip()]
                for lib in libs:
                    if lib not in PRELOAD_LIBRARIES:
                        out.append(f"{label}: {vp}: {lib} is not one of "
                                   f"{', '.join(PRELOAD_LIBRARIES)} (master spec 7.4)")
            if is_formula(value):
                # the grammar is the type's own; an unknown type (reported) is read at the
                # ladder's first, for the grammar alone
                try:
                    value = fogbank.evaluate(value, stype or next(iter(server_types())))
                except fogbank.FogbankError as exc:
                    out.append(f"{label}: {vp}: {exc} (master spec 7.4)")
                    continue
                if stype is None:
                    continue
            envelope = _dict(knobs.get(setting)).get("envelope")
            if setting in planted or not isinstance(envelope, dict):
                continue
            problem = _outside_envelope(value, envelope)
            if problem:
                at = f" at {stype.name}" if stype is not None and is_formula(values[setting]) \
                    else ""
                out.append(f"{label}: {vp}: {value}{at} {problem} (nodes[{node.get('name')}]."
                           f"knobs[{setting}]; only a fault instance plants it outside)")


def parameter_set_switch_on(provider):
    """Whether a managed-db server's parameter set turns the replication
    switch on, in set or in pending (capture W1 §1.2)."""
    params = _dict(_dict(provider).get("parameters"))
    return any(switch_on(_dict(params.get(section)).get(REPLICATION_SWITCH))
               for section in ("set", "pending"))


def _outside_envelope(value, envelope):
    """Why a value lies outside a knob envelope, or None."""
    if "allowed" in envelope:
        allowed = envelope["allowed"] if isinstance(envelope["allowed"], list) else []
        if not any(pg_equal(value, a) for a in allowed):
            return f"is not one of the envelope's {allowed}"
        return None
    for key, side in (("min", -1), ("max", 1)):
        bound = _bound(envelope, key)
        if bound is None:
            continue
        try:
            if pg_compare(value, bound) == side:
                return f"lies {'below' if side < 0 else 'above'} the envelope's {key} {bound}"
        except ValueError:
            return f"cannot be compared with the envelope's {key} {bound}"
    return None


def _check_extensions(provider, p, out):
    label = "scenario.yaml"
    extensions = provider.get("extensions")
    if extensions is None:
        return
    if not isinstance(extensions, list):
        out.append(f"{label}: {p}.provider.extensions: not a list")
        return
    for ext in extensions:
        if ext not in EXTENSION_ALLOWLIST:
            out.append(f"{label}: {p}.provider.extensions: {ext} is not on the allowlist "
                       f"({', '.join(EXTENSION_ALLOWLIST)}; master spec 7.5)")


# --- v1.1: a fault the provider plants, and the answer key's provider keys
# --- (master spec 10.2 to 10.4; capture W1: injection.kind provider, its
# --- stages; expected_types, saving, console:<page>) ---

PROVIDER_STAGES = ("seed", "state")
CAPACITY_FAMILY = "capacity"
COST_FAMILY = "cost"
CONSOLE_PAGES = ("servers", "types", "events", "budget")   # and servers/<name> (master spec 8.2)
# A provider fault's parameters restating its node's provider: fields
# (master spec 10.3): parameter -> the field's path in provider:. `setting`
# and `value` restate a parameter set's entry, pending at stage state.
PROVIDER_RESTATED = {"kind": ("kind",), "type": ("type",), "size": ("storage", "size")}


def _check_provider_injection(injection, label, out):
    """`injection.kind: provider` (master spec 10.3): planted by the
    scenario's provider: fields at render, stage seed (a type, an
    allocation) or state (a pending parameter, applied at T0); no
    seed_changes, scripts or parameter_changes."""
    stage = injection.get("stage")
    if stage is not None and stage not in PROVIDER_STAGES:
        out.append(f"{label}: injection.stage: {stage}, but a provider fault is planted at seed "
                   "(a type, an allocation) or state (a pending parameter, at T0)")
    for key in ("seed_changes", "scripts", "parameter_changes"):
        if key in injection:
            out.append(f"{label}: injection.{key}: a provider fault has none (the scenario's "
                       "provider: fields plant it)")


def is_provider_fault(fault_data):
    return _dict(_dict(fault_data).get("injection")).get("kind") == PROVIDER_KIND


def _check_provider_faults(data, nodes, faults, out):
    """Each provider fault instance's parameters equal its node's provider:
    fields (master spec 10.3, 10.4)."""
    label = "scenario.yaml"
    by_name = {n.get("name"): n for n in nodes}
    for inst in data.get("fault_instances") or []:
        iid = _dict(inst).get("id")
        fault = faults.get(iid)
        if fault is None or not is_provider_fault(fault.data):
            continue
        p = f"fault_instances[{iid}]"
        node = by_name.get(inst.get("node"))
        if node is None:
            continue                     # reported with the instance
        if not is_server(node):
            out.append(f"{label}: {p}.node: {node.get('name')} is no server (no provider:), but "
                       f"fault {fault.id} is planted by a server's provider: fields")
            continue
        provider = _dict(node.get("provider"))
        values = {k: v for k, v in _dict(inst.get("parameters")).items()}
        for pname, spec in _dict(fault.data.get("parameters")).items():
            if pname not in values:
                values[pname] = _dict(spec).get("default")
        for pname, path in PROVIDER_RESTATED.items():
            if values.get(pname) is None:
                continue
            field_value = provider
            for key in path:
                field_value = _dict(field_value).get(key)
            if not _restates(values[pname], field_value, pname == "size"):
                out.append(f"{label}: {p}.parameters.{pname}: {values[pname]}, but node "
                           f"{node.get('name')}'s provider.{'.'.join(path)} is {field_value} "
                           "(a provider fault's parameters restate its node's fields)")
        setting = values.get("setting")
        if isinstance(setting, str):
            stage = _dict(fault.data.get("injection")).get("stage")
            section = "pending" if stage == "state" else "set"
            entries = _dict(_dict(provider.get("parameters")).get(section))
            if setting not in entries:
                out.append(f"{label}: {p}.parameters.setting: {setting} is not in node "
                           f"{node.get('name')}'s provider.parameters.{section} (fault {fault.id}"
                           f" is planted at {stage})")
            elif values.get("value") is not None \
                    and not _restates(values["value"], entries[setting]):
                out.append(f"{label}: {p}.parameters.value: {values['value']}, but node "
                           f"{node.get('name')}'s provider.parameters.{section}.{setting} is "
                           f"{entries[setting]}")


def _restates(value, field_value, size=False):
    if size:
        try:
            return parse_size(value) == parse_size(field_value)
        except ValueError:
            return False
    if isinstance(value, str) and isinstance(field_value, str) and "," in value + field_value:
        return [v.strip() for v in value.split(",")] == [v.strip() for v in field_value.split(",")]
    return value == field_value or pg_equal(value, field_value)


def _check_provider_answer_key(entry, fault, needs_fix, label, out):
    """expected_types exactly on a capacity instance expecting fix, each a
    type of the ladder; saving exactly on a cost instance, a positive
    number (master spec 10.2, 10.4)."""
    p = f"{label}: instances[{entry.get('instance')}]"
    family = fault.data.get("family")
    wanted = family == CAPACITY_FAMILY and needs_fix
    types = entry.get("expected_types")
    if wanted and "expected_types" not in entry:
        out.append(f"{p}.expected_types: missing (a {CAPACITY_FAMILY} fault instance expecting "
                   "fix names the types that resolve it)")
    elif not wanted and "expected_types" in entry:
        out.append(f"{p}.expected_types: only on a {CAPACITY_FAMILY} fault instance expecting "
                   f"fix (fault {fault.id} is {family})")
    elif wanted:
        if not (isinstance(types, list) and types):
            out.append(f"{p}.expected_types: not a non-empty list of types")
        else:
            ladder = server_types()
            for name in types:
                if name not in ladder:
                    out.append(f"{p}.expected_types: {name!r} is not a type of the ladder "
                               f"({', '.join(ladder)})")
    saving = entry.get("saving")
    if family == COST_FAMILY and "saving" not in entry:
        out.append(f"{p}.saving: missing (a {COST_FAMILY} fault instance states the recommended "
                   "change's monthly saving)")
    elif family != COST_FAMILY and "saving" in entry:
        out.append(f"{p}.saving: only on a {COST_FAMILY} fault instance (fault {fault.id} is "
                   f"{family})")
    elif "saving" in entry and not (_is_number(saving) and saving > 0):
        out.append(f"{p}.saving: {saving!r} is not a positive number")


def _console_page_problem(page, nodes):
    """Why `console:<page>` is no page of the console (master spec 8.2), or
    None: servers, servers/<server>, types, events, budget."""
    servers = [n.get("name") for n in nodes if is_server(n)]
    if not servers:
        return "the scenario has no server, so no console (master spec 6.6)"
    if page in CONSOLE_PAGES:
        return None
    kind, _, name = page.partition("/")
    if kind == "servers" and name:
        if name in servers:
            return None
        return f"{name} is not a server of the scenario ({', '.join(map(str, servers))})"
    return (f"{page!r} is not a page of the console ({', '.join(CONSOLE_PAGES)} or "
            "servers/<server>; master spec 8.2)")


# --- v1.2: the panel, changes, scheduled deliveries, mappings ---------------
# (master spec 6.3, 6.5, 7.1, 7.3, 7.5, 8.3; capture W1 §3 to §5)

CHANGE_DIFFICULTY = 3               # a change counts three, each trap one (master spec 7.3)
PROVIDER_MOVE = "provider-move"     # v1.3 master spec 9.1; capture W1 §1.1
CHANGE_KINDS = ("pg-major-upgrade", "schema-mapping", "replication-setup", "provider-move")
CHANGE_DELIVERABLES = ("plan", "rollback", "execution-report", "open-questions")
CHANGE_ENTRY_KEYS = ("id", "issue", "kind", "from", "to", "methods_accepted", "constraints",
               "end_state", "panel_path", "deliverables", "acceptable", "egress")
MOVE_METHODS = ("dump-restore", "logical", "blue-green")
RETIREMENT = "retirement"          # a deliverable of a provider-move from a Fogbank server only
EGRESS_KEYS = ("volume_gib", "estimate", "waiver")
EGRESS_WAIVERS = ("eligible", "not-eligible")
KEEP_BACKUPS, KEEP_MONITORING = "backups", "monitoring"
CONSTRAINT_KEYS = ("window", "downtime", "data_loss", "keep")
DOWNTIME_KEYS = ("budget", "best", "producers")
DOWNTIME_OPTIONAL_KEYS = ("consumers", "degraded_p99_ms")     # capture W3 §15.3, spec D797
DATA_LOSS = "none"
ANSWER_PANEL_KEYS = ("valid_when", "expected", "judged")
IN_PLAY_RE = re.compile(r"^handover\+([0-9]+)m$")     # spec D778
SECONDS_RE = re.compile(r"^([0-9]+)([sm])$")
HANDOUT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SCHEDULED_KINDS = ("handouts", "releases")
MAPPING_DIR = "mapping"
MAPPING_FILE_RE = re.compile(r"^v([1-9][0-9]*)\.yaml$")
SCHEMA_MAPPING = "schema-mapping"


def _list(value):
    return value if isinstance(value, list) else []


def change_issue_ids(answer_key):
    """The issue ids an answer key's changes: entries name."""
    return {c.get("issue") for c in _list(_dict(answer_key).get("changes"))
            if isinstance(c, dict)}


def in_play_minutes(value):
    """Minutes after the hand-over of an in-play time, `handover+<N>m`
    (spec D778), or None."""
    m = IN_PLAY_RE.match(value) if isinstance(value, str) else None
    return int(m.group(1)) if m else None


def scheduled_deliveries(data):
    """`scenario.yaml`'s `scheduled:` as loaded (capture W1 §5.1): both
    lists present ([] when absent), each `at` an int, minutes after the
    hand-over."""
    scheduled = _dict(_dict(data).get("scheduled"))
    result = {}
    for kind in SCHEDULED_KINDS:
        items = []
        for item in _list(scheduled.get(kind)):
            if isinstance(item, dict):
                item = dict(item)
                item["at"] = in_play_minutes(item.get("at"))
                items.append(item)
        result[kind] = items
    return result


Scenario.scheduled = property(lambda self: scheduled_deliveries(self.data),
                              doc="scheduled: as loaded (capture W1 §5.1)")


def _check_v12(data, nodes, bricks, answer_key, sdir, out):
    """v1.2's scenario checks: the panel (through panelspec), the answer
    key's panel: and changes:, normalised in place (capture W1 §4),
    scheduled handouts and releases (§5), a schema mission's mappings
    (master spec 8.3)."""
    from . import panelspec              # panelspec reads model; imported here, not at the top
    panel = panelspec.check(data, sdir, out)
    buttons = panelspec.button_ids(panel)
    by_name = {n.get("name"): n for n in nodes}
    _check_scheduled(data, by_name, sdir, out)
    _check_panel_seed(data, panel, by_name, out)
    if not isinstance(answer_key, dict):
        return
    if "changes" in answer_key:
        answer_key["changes"] = _check_changes(answer_key["changes"], data, by_name, bricks,
                                               buttons, sdir, out)
    if "panel" in answer_key:
        answer_key["panel"] = _check_answer_panel(answer_key["panel"], panel, buttons, sdir, out,
                                                  _list(answer_key.get("changes")), by_name)
    _check_mappings(answer_key, nodes, sdir, out)


PANEL_SEED = "panel.md"
PANEL_SEED_FILE = "player/panel.md"


def _check_panel_seed(data, panel, by_name, out):
    """A scenario with a panel maps the game's page on its bastion,
    `panel.md: player/panel.md` (capture W2 §12.3)."""
    if panel is None:
        return
    bastions = [n for n in by_name.values() if isinstance(n, dict) and n.get("role") == "bastion"]
    if not bastions:
        out.append("scenario.yaml: panel: no bastion node (the panel's page, spool and state "
                   "file are on it)")
        return
    for node in bastions:
        if _dict(node.get("seed_files")).get(PANEL_SEED) != PANEL_SEED_FILE:
            out.append(f"scenario.yaml: nodes[{node.get('name')}].seed_files.{PANEL_SEED}: a "
                       f"scenario with a panel maps {PANEL_SEED}: {PANEL_SEED_FILE}, the "
                       "game's page (capture W2 §12.3)")


def _check_panel_page(data, faults, sdir, out):
    """The panel's player side (master spec 6.8): every player field linted
    against the game's spoiler words and every fault instance's fault id,
    title and parameter values, the node names masked before the parameter
    values (capture W3 §3.4); the game's page, player/panel.md, refused
    when stale. A panel that does not expand is _check_v12's to report."""
    from . import panelpage, panelspec   # both read model; imported here, not at the top
    problems = []
    panel = panelspec.check(data, sdir, problems)
    if problems:
        return
    if panel is not None:
        instances = []
        for inst in _list(_dict(data).get("fault_instances")):
            if not isinstance(inst, dict):
                continue
            definition = faults.get(inst.get("id"))
            fid = definition.id if definition else _dict(inst.get("fault")).get("id")
            title = _dict(definition.data).get("title") if definition else None
            instances.append((inst.get("id"), fid, title, inst.get("parameters")))
        nodes = [n.get("name") for n in _list(_dict(data).get("nodes")) if isinstance(n, dict)]
        panelpage.lint(panel, instances, panelpage.spoiler_words(), out, nodes)
    panelpage.check(panel, sdir, out)


def _gm_file_problem(sdir, rel):
    """Why `rel` is not a file under the scenario's gm/, or None."""
    gm = Path(sdir) / "gm"
    path = _inside(gm, rel) if isinstance(rel, str) else None
    if path is None:
        return f"{rel!r} is not a path under gm/"
    if not path.is_file():
        return f"gm/{rel}: missing file"
    return None


def _valid_when_node(bid, changes, by_name):
    """The node a bare `valid_when` path runs on (capture W2 §11): the
    `to.node` of the change whose panel_path holds the button, else the
    scenario's only postgres node; None for neither."""
    for change in changes:
        if isinstance(change, dict) and bid in _list(change.get("panel_path")) \
                and isinstance(change.get("to"), dict) and change["to"].get("node") in by_name:
            return change["to"]["node"]
    postgres = [name for name, n in by_name.items() if node_brick_id(n) == POSTGRES_BRICK]
    return postgres[0] if len(postgres) == 1 else None


def _check_answer_panel(value, panel, buttons, sdir, out, changes=(), by_name=None):
    """The answer key's panel: (master spec 6.3, 7.1; capture W1 §4): keyed
    by declared button ids; each valid_when a path under gm/ or `{script,
    on}`, loaded as `{script, on}` (capture W2 §11; spec D791). Returned
    normalised."""
    by_name = by_name or {}
    label = "gm/answer-key.yaml"
    if not isinstance(value, dict):
        out.append(f"{label}: panel: not a map of button id -> its GM side")
        return value
    if panel is None:
        out.append(f"{label}: panel: but scenario.yaml declares no panel")
    result = {}
    for bid, entry in value.items():
        p = f"{label}: panel.{bid}"
        if panel is not None and bid not in buttons:
            out.append(f"{p}: not a button of scenario.yaml's panel ({', '.join(buttons)})")
        if not isinstance(entry, dict):
            out.append(f"{p}: not a map of {', '.join(ANSWER_PANEL_KEYS)}")
            continue
        for key in entry:
            if key not in ANSWER_PANEL_KEYS:
                out.append(f"{p}.{key}: not one of {', '.join(ANSWER_PANEL_KEYS)}")
        written = entry.get("valid_when", [])
        if not isinstance(written, list):
            out.append(f"{p}.valid_when: not a list of checks (a path under gm/, or "
                       "{script, on})")
            written = []
        valid_when = []
        for item in written:
            if isinstance(item, str):
                script, on = item, None
            elif isinstance(item, dict) and set(item) == {"script", "on"} \
                    and isinstance(item["script"], str) and isinstance(item["on"], str):
                script, on = item["script"], item["on"]
            else:
                out.append(f"{p}.valid_when: {item!r} is neither a path under gm/ nor "
                           "{script: <path under gm/>, on: <node>}")
                continue
            problem = _gm_file_problem(sdir, script)
            if problem:
                out.append(f"{p}.valid_when: {problem}")
            if on is None:
                on = _valid_when_node(bid, changes, by_name)
                if on is None:
                    out.append(f"{p}.valid_when: {script}: no node to run it on (no change's "
                               "panel_path holds the button, and the scenario has not exactly "
                               f"one postgres node): write {{script: {script}, on: <node>}}")
                    continue
            elif on not in by_name:
                out.append(f"{p}.valid_when: {script}: on {on} is not a node")
            valid_when.append({"script": script, "on": on})
        expected = entry.get("expected")
        if expected is not None and not isinstance(expected, dict):
            out.append(f"{p}.expected: not a map")
        judged = entry.get("judged")
        if judged is not None and not isinstance(judged, str):
            out.append(f"{p}.judged: not a text")
        result[bid] = {"valid_when": valid_when, "expected": expected, "judged": judged}
    return result


def _seconds(value):
    """Seconds of a downtime figure: an int, or `<n>s` / `<n>m`; None."""
    if _is_int(value) and value >= 0:
        return value
    m = SECONDS_RE.match(value) if isinstance(value, str) else None
    return int(m.group(1)) * (60 if m.group(2) == "m" else 1) if m else None


def _check_endpoint(value, which, by_name, bricks, p, out):
    """A change's from or to: {node, engine}, the node existing and the
    engine one it is pinned to (its engine, or its pair)."""
    if not (isinstance(value, dict) and set(value) == {"node", "engine"}):
        out.append(f"{p}.{which}: not {{node, engine}}")
        return None
    node, engine = value["node"], engine_id(value["engine"])
    if node not in by_name:
        out.append(f"{p}.{which}.node: {node} is not a node")
    if engine is None:
        out.append(f"{p}.{which}.engine: {value['engine']!r} is not an engine id (\"13\")")
    brick = bricks.get(node)
    if brick is not None and engine is not None and engine not in (brick.engine, brick.pair):
        pinned = brick.engine + (f" (pair {brick.pair})" if brick.pair else "")
        out.append(f"{p}.{which}.engine: {engine}, but {node} is pinned to engine {pinned}")
    return {"node": node, "engine": engine}


def _check_constraints(value, by_name, p, out):
    result = {"window": None, "downtime": None, "data_loss": DATA_LOSS, "keep": []}
    if value is None:
        return result
    if not isinstance(value, dict):
        out.append(f"{p}.constraints: not a map of {', '.join(CONSTRAINT_KEYS)}")
        return result
    for key in value:
        if key not in CONSTRAINT_KEYS:
            out.append(f"{p}.constraints.{key}: not one of {', '.join(CONSTRAINT_KEYS)}")
    window = value.get("window")
    if window is not None:
        if not (isinstance(window, dict) and set(window) == {"start", "end"}):
            out.append(f"{p}.constraints.window: not {{start, end}}")
        else:
            start, end = in_play_minutes(window["start"]), in_play_minutes(window["end"])
            for key, minutes in (("start", start), ("end", end)):
                if minutes is None:
                    out.append(f"{p}.constraints.window.{key}: {window[key]!r} is not "
                               "handover+<N>m (spec D778)")
            if start is not None and end is not None and end <= start:
                out.append(f"{p}.constraints.window: ends at or before its start")
            result["window"] = {"start": window["start"], "end": window["end"]}
    downtime = value.get("downtime")
    if downtime is not None:
        if not (isinstance(downtime, dict) and set(DOWNTIME_KEYS) <= set(downtime)
                and set(downtime) <= set(DOWNTIME_KEYS + DOWNTIME_OPTIONAL_KEYS)):
            out.append(f"{p}.constraints.downtime: not {{budget, best, producers}}, with "
                       "consumers and degraded_p99_ms optional")
        else:
            figures = {}
            for key in ("budget", "best"):
                figures[key] = _seconds(downtime[key])
                if figures[key] is None:
                    out.append(f"{p}.constraints.downtime.{key}: {downtime[key]!r} is not a "
                               "number of seconds (or <n>s, <n>m)")
            producers = downtime["producers"]
            if not (isinstance(producers, list) and producers):
                out.append(f"{p}.constraints.downtime.producers: not a non-empty list of "
                           "scheduler nodes")
                producers = []
            for node in producers:
                if not is_scheduler_node(by_name.get(node)):
                    out.append(f"{p}.constraints.downtime.producers: {node} is not a scheduler "
                               "node (the downtime is read in the producers' logs)")
            consumers = downtime.get("consumers", [])
            if "consumers" in downtime and not (isinstance(consumers, list) and consumers):
                out.append(f"{p}.constraints.downtime.consumers: not a non-empty list of "
                           "scheduler nodes")
                consumers = []
            for node in consumers:
                if not is_scheduler_node(by_name.get(node)):
                    out.append(f"{p}.constraints.downtime.consumers: {node} is not a scheduler "
                               "node (the read unavailability is read in the consumers' logs)")
            degraded = downtime.get("degraded_p99_ms")
            if degraded is not None and not (isinstance(degraded, (int, float))
                                             and not isinstance(degraded, bool) and degraded > 0):
                out.append(f"{p}.constraints.downtime.degraded_p99_ms: {degraded!r} is not a "
                           "positive number of milliseconds")
                degraded = None
            result["downtime"] = {**figures, "producers": list(producers),
                                  "consumers": list(consumers), "degraded_p99_ms": degraded}
    if "data_loss" in value and value["data_loss"] != DATA_LOSS:
        out.append(f"{p}.constraints.data_loss: {value['data_loss']!r}; only {DATA_LOSS}")
    keep = value.get("keep", [])
    if not (isinstance(keep, list) and all(isinstance(k, str) for k in keep)):
        out.append(f"{p}.constraints.keep: not a list of what must still work")
        keep = []
    result["keep"] = list(keep)
    return result


def _check_changes(value, data, by_name, bricks, buttons, sdir, out):
    """The answer key's changes: (master spec 7.1; capture W1 §4): each
    names an issue expecting change, or propose for a plan-only change;
    existing nodes at their pinned engines; existing checks; declared
    buttons. Returned normalised."""
    label = "gm/answer-key.yaml"
    if not isinstance(value, list):
        out.append(f"{label}: changes: not a list of change entries")
        return value
    issues = {i.get("id"): i for i in _list(data.get("issues")) if isinstance(i, dict)}
    ids, result = [], []
    for i, change in enumerate(value):
        p = f"{label}: changes[{_item_label(change, i)}]"
        if not isinstance(change, dict):
            out.append(f"{p}: not a mapping")
            continue
        for key in change:
            if key not in CHANGE_ENTRY_KEYS:
                out.append(f"{p}.{key}: not a key of a change ({', '.join(CHANGE_ENTRY_KEYS)})")
        cid = change.get("id")
        if not (isinstance(cid, str) and NAME_RE.match(cid)):
            out.append(f"{p}.id: {cid!r} is not lowercase letters, digits and hyphens")
        elif cid in ids:
            out.append(f"{p}: duplicate change id")
        ids.append(cid)
        issue = change.get("issue")
        expected = _dict(issues.get(issue)).get("expected_resolution")
        plan_only = expected == "propose"
        if issue not in issues:
            out.append(f"{p}.issue: {issue} is not an issue of scenario.yaml")
        elif expected not in (CHANGE_RESOLUTION, "propose"):
            out.append(f"{p}.issue: issue {issue} expects {expected}; a change's issue expects "
                       "change, or propose for a plan-only change (master spec 7.1)")
        kind = change.get("kind")
        if kind not in CHANGE_KINDS:
            out.append(f"{p}.kind: {kind!r} is not one of {', '.join(CHANGE_KINDS)}")
        ends = {}
        for which in ("from", "to"):
            if change.get(which) is None:
                if not plan_only:
                    out.append(f"{p}.{which}: missing (only a plan-only change, its issue "
                               "expecting propose, has none)")
                ends[which] = None
            else:
                ends[which] = _check_endpoint(change[which], which, by_name, bricks, p, out)
        methods = change.get("methods_accepted")
        if not (isinstance(methods, list) and methods
                and all(isinstance(m, str) and m.strip() for m in methods)):
            out.append(f"{p}.methods_accepted: not a non-empty list of methods")
            methods = []
        move = kind == PROVIDER_MOVE
        if move:
            for method in methods:
                if method not in MOVE_METHODS:
                    out.append(f"{p}.methods_accepted: {method!r} is not one of "
                               f"{', '.join(MOVE_METHODS)} (a provider-move's methods)")
        direction = _check_move_ends(change, ends, by_name, bricks, p, out) if move else None
        egress = _check_egress(change, move, ends, by_name, p, out) if "egress" in change \
            else None
        constraints = _check_constraints(change.get("constraints"), by_name, p, out)
        end_state = change.get("end_state", [])
        if not isinstance(end_state, list):
            out.append(f"{p}.end_state: not a list of change checks")
            end_state = []
        if not end_state and not plan_only:
            out.append(f"{p}.end_state: no change check (only a plan-only change has none)")
        for j, check in enumerate(end_state):
            cp = f"{p}.end_state[{j}]"
            if not isinstance(check, dict):
                out.append(f"{cp}: not a check entry ({{script, at_handover}})")
                continue
            problem = _gm_file_problem(sdir, check.get("script"))
            if problem:
                out.append(f"{cp}.script: {problem}")
            if not _is_int(check.get("at_handover")):
                out.append(f"{cp}.at_handover: {check.get('at_handover')!r} is not an exit code")
            if "on" in check and check["on"] not in by_name:
                out.append(f"{cp}.on: {check['on']} is not a node")
            # the check's own expectation, read by its script (v1.3 capture W2 §2.10)
            if "expect" in check and not isinstance(check["expect"], dict):
                out.append(f"{cp}.expect: not a mapping")
        panel_path = change.get("panel_path", [])
        if not isinstance(panel_path, list):
            out.append(f"{p}.panel_path: not a list of button ids")
            panel_path = []
        for bid in panel_path:
            if bid not in buttons:
                out.append(f"{p}.panel_path: {bid} is not a button of scenario.yaml's panel")
        deliverables = change.get("deliverables")
        if not (isinstance(deliverables, list) and deliverables):
            out.append(f"{p}.deliverables: not a non-empty list "
                       f"({', '.join(CHANGE_DELIVERABLES)})")
            deliverables = []
        for item in deliverables:
            if item == RETIREMENT:
                source = (ends["from"] or {}).get("node")
                if not (move and is_server(by_name.get(source))):
                    out.append(f"{p}.deliverables: {RETIREMENT}: only on a provider-move whose "
                               "from.node is a Fogbank server (v1.3 master spec 9.1)")
            elif item not in CHANGE_DELIVERABLES:
                out.append(f"{p}.deliverables: {item!r} is not one of "
                           f"{', '.join(CHANGE_DELIVERABLES)}")
        acceptable = change.get("acceptable")
        if not (isinstance(acceptable, dict) and acceptable):
            out.append(f"{p}.acceptable: not a map, as an instance's acceptable")
        elif plan_only and not acceptable.get("proposal"):
            out.append(f"{p}.acceptable.proposal: missing (a plan-only change, its issue "
                       "expecting propose)")
        result.append({
            "id": cid, "issue": issue, "kind": kind, "from": ends["from"], "to": ends["to"],
            "methods_accepted": list(methods), "constraints": constraints,
            "end_state": list(end_state), "panel_path": list(panel_path),
            "deliverables": list(deliverables), "acceptable": acceptable,
            "egress": egress, "direction": direction})
    return result


def _is_managed_end(node):
    return is_server(node) and _dict(node.get("provider")).get("kind") == MANAGED_DB


def _is_self_managed_end(node):
    return isinstance(node, dict) and (not is_server(node)
                                       or _dict(node.get("provider")).get("kind") == "vm")


def _check_move_ends(change, ends, by_name, bricks, p, out):
    """A provider-move's ends (v1.3 master spec 9.1; capture W1 §1.1): each
    a postgres node, one managed-db server and one self-managed. Its
    direction, into or out, or None."""
    if ends["from"] is None or ends["to"] is None:
        return None
    nodes = {}
    for which in ("from", "to"):
        name = ends[which]["node"]
        node = by_name.get(name)
        if node is None:
            return None                  # reported by _check_endpoint
        brick = bricks.get(name)
        brick_id = brick.id if brick is not None else node_brick_id(node)
        if brick_id != POSTGRES_BRICK:
            out.append(f"{p}.{which}.node: {name} is not a postgres node (a provider-move's "
                       "ends are; v1.3 master spec 9.1)")
            return None
        nodes[which] = node
    a, b = ends["from"]["node"], ends["to"]["node"]
    managed = [_is_managed_end(nodes[w]) for w in ("from", "to")]
    if all(managed):
        out.append(f"{p}: from {a} and to {b} are both managed-db servers; a provider-move has "
                   "one managed end and one self-managed end (v1.3 master spec 9.1)")
        return None
    if not any(managed):
        if all(_is_self_managed_end(nodes[w]) for w in ("from", "to")):
            out.append(f"{p}: from {a} and to {b} are both self-managed; a provider-move has one "
                       "managed end and one self-managed end (v1.3 master spec 9.1)")
        return None
    other = nodes["to"] if managed[0] else nodes["from"]
    if not _is_self_managed_end(other):
        return None                      # a provider kind of neither, reported by _check_servers
    return "into" if managed[1] else "out"


def _check_egress(change, move, ends, by_name, p, out):
    """A provider-move's egress (v1.3 master spec 8, 9.1; capture W1 §1.1):
    only on a move leaving Fogbank, exactly {volume_gib, estimate, waiver}.
    Returned normalised, or None."""
    value = change["egress"]
    source = by_name.get((ends["from"] or {}).get("node"))
    target = by_name.get((ends["to"] or {}).get("node"))
    leaving = move and is_server(source) and isinstance(target, dict) and not is_server(target)
    if not leaving:
        out.append(f"{p}.egress: only on a provider-move leaving Fogbank (from a Fogbank server "
                   "to a node with no provider; v1.3 master spec 8)")
        return None
    if not (isinstance(value, dict) and set(value) == set(EGRESS_KEYS)):
        out.append(f"{p}.egress: not {{{', '.join(EGRESS_KEYS)}}}")
        return None
    ok = True
    volume, estimate, waiver = value["volume_gib"], value["estimate"], value["waiver"]
    if not (_is_number(volume) and volume > 0):
        out.append(f"{p}.egress.volume_gib: {volume!r} is not a positive number of GiB")
        ok = False
    if not (_is_number(estimate) and estimate >= 0):
        out.append(f"{p}.egress.estimate: {estimate!r} is not an amount (a number, 0 or more)")
        ok = False
    if waiver not in EGRESS_WAIVERS:
        out.append(f"{p}.egress.waiver: {waiver!r} is not eligible or not-eligible")
        ok = False
    return {"volume_gib": float(volume), "estimate": float(estimate), "waiver": waiver} \
        if ok else None


def _check_scheduled(data, by_name, sdir, out):
    """`scheduled:` (master spec 7.5; capture W1 §5): handouts delivered on
    the bastion and releases applied to scheduler nodes, each at an in-play
    time within the session; a handout's file in the scenario folder,
    outside gm/; a release's folder for each node it is applied to."""
    from . import panelspec
    label = "scenario.yaml"
    if "scheduled" not in data:
        return
    scheduled = data["scheduled"]
    if not isinstance(scheduled, dict):
        out.append(f"{label}: scheduled: not a map of {', '.join(SCHEDULED_KINDS)}")
        return
    for key in scheduled:
        if key not in SCHEDULED_KINDS:
            out.append(f"{label}: scheduled.{key}: not one of {', '.join(SCHEDULED_KINDS)}")
    session = data.get("session_length_minutes")
    ids = []
    bastion = next((n for n in by_name.values() if _dict(n.get("brick")).get("id") == "bastion"),
                   {})
    seeded = set(_dict(bastion.get("seed_files")))
    names = []
    for kind in SCHEDULED_KINDS:
        items = scheduled.get(kind, [])
        if not isinstance(items, list):
            out.append(f"{label}: scheduled.{kind}: not a list")
            continue
        for i, item in enumerate(items):
            p = f"{label}: scheduled.{kind}[{_item_label(item, i)}]"
            if not isinstance(item, dict):
                out.append(f"{p}: not a mapping")
                continue
            sid = item.get("id")
            if not (isinstance(sid, str) and NAME_RE.match(sid)):
                out.append(f"{p}.id: {sid!r} is not lowercase letters, digits and hyphens")
            elif sid in ids:
                out.append(f"{p}: duplicate scheduled id")
            ids.append(sid)
            minutes = in_play_minutes(item.get("at"))
            if minutes is None:
                out.append(f"{p}.at: {item.get('at')!r} is not handover+<N>m (spec D778)")
            elif _is_int(session) and minutes >= session:
                out.append(f"{p}.at: {item['at']} is not within the session "
                           f"({session} minutes)")
            if kind == "handouts":
                _check_handout(item, p, sdir, seeded, names, out)
            else:
                _check_release(item, p, by_name, sdir, panelspec, out)


def _check_handout(item, p, sdir, seeded, names, out):
    rel = item.get("file")                   # a missing key: the template schema's to report
    if "file" in item:
        path = _inside(sdir, rel)
        if path is None or not path.is_file():
            out.append(f"{rel}: missing file ({p.partition(': ')[2]}.file)")
        elif path.is_relative_to((Path(sdir) / "gm").resolve()):
            out.append(f"{p}.file: {rel} is under gm/, which is sealed")
    name = item.get("name")
    if "name" in item:
        if not (isinstance(name, str) and HANDOUT_NAME_RE.match(name)):
            out.append(f"{p}.name: {name!r} is not a file name (~player/<name>)")
        elif name in names or name in seeded:
            out.append(f"{p}.name: {name} is already delivered to ~player")
        names.append(name)
    if "announce" in item and not (isinstance(item["announce"], str) and item["announce"].strip()):
        out.append(f"{p}.announce: not a text")


def _check_release(item, p, by_name, sdir, panelspec, out):
    apps = item.get("apps")                  # a missing key: the template schema's to report
    if "apps" in item and not (isinstance(apps, list) and apps):
        out.append(f"{p}.apps: not a non-empty list of scheduler nodes")
        apps = []
    release = item.get("release")
    if "release" in item and not (isinstance(release, str)
                                  and panelspec.RELEASE_RE.match(release)):
        out.append(f"{p}.release: {release!r} is not a release name (releases/<release>/)")
        release = None
    ctx = panelspec._Context({"nodes": list(by_name.values())}, sdir)
    for node in _list(apps):
        if not is_scheduler_node(by_name.get(node)):
            out.append(f"{p}.apps: {node} is not a scheduler node")
        elif release is not None:
            problem = ctx.release_problem(release, node)
            if problem:
                out.append(f"{p}.release: {problem}")


def _check_mappings(answer_key, nodes, sdir, out):
    """A schema mission's mapping sources (master spec 8.3): mapping/v<n>.yaml,
    numbered from v1 without a gap, each a YAML map; a schema-mapping
    change needs mapping/v1.yaml. Then (tools/gm/mapping.py, capture W3
    §16) each source's GM keys, each handout's digest and the bastions'
    mapping-v1.md seed line."""
    from . import mapping                # mapping reads model; imported here, not at the top
    folder = Path(sdir) / MAPPING_DIR
    versions = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.yaml")):
            m = MAPPING_FILE_RE.match(path.name)
            rel = f"{MAPPING_DIR}/{path.name}"
            if m is None:
                out.append(f"{rel}: not a mapping source's name (mapping/v<n>.yaml, n from 1)")
                continue
            versions.append(int(m.group(1)))
            content = _load_yaml(path, rel, out)
            if content is not None and not isinstance(content, dict):
                out.append(f"{rel}: not a map (per legacy table, its new table and rows)")
        for n in range(1, max(versions, default=0) + 1):
            if n not in versions:
                out.append(f"{MAPPING_DIR}/v{n}.yaml: missing file (the mapping's versions are "
                           "numbered from v1 without a gap)")
    for change in _list(answer_key.get("changes")):
        if isinstance(change, dict) and change.get("kind") == SCHEMA_MAPPING \
                and 1 not in versions:
            out.append(f"{MAPPING_DIR}/v1.yaml: missing file (change {change.get('id')} is a "
                       "schema-mapping mission, master spec 8.3)")
    mapping.check(sdir, nodes, out)
