"""Fogbank Cloud's managed actions: a `managed-db` server's parameter set,
extensions and logs (v1.1 master spec 7.2, 7.4 to 7.6, 6.8, 6.9; capture W2
§4.6 and §7, spec D689, D690, D694, D701, D712).

`provider.py`'s registry names this module's functions: the actions
`set_param`, `set_params`, `enable_extension`, `download_log`, each called
as `function(ctx, request) -> requests.Outcome`, and the hooks
`initialize`, `server_state`, `before_resize` (W2 §7).

- **The include** `/etc/fogbank/params.conf`, root-owned on the node's
  `gmstate` volume (the `postgres` brick's managed mode), is the provider's
  record: the brick's two first lines (its header and `allow_alter_system
  = off`), the provider's marks (`# fogbank: game <id>`, `type <type>`,
  `pending planted`, `extension <name> <database or -> [waiting]`), the
  parameter set in the order it was written (`<name> = '<value>'`, a
  formula's value computed for the type with the formula after `#
  fogbank:`), then the fill's GM-marked lines (`# gm: <tag>`, spec D694),
  last so they win while they stand. Rewriting the set keeps them; the set
  never shows them. Between the marks and the set, the provider's own
  lines (`# provider: switch|default`, v1.3 capture W2 §2.2): what the
  replication switch writes, the slot bounds' defaults while it is on, and
  the default `log_line_prefix`, so the set's own values win over them.
- **v1.3's rules** (master spec 6.1, 6.4; W2 §2.2, §2.3): the switch and
  the slot bounds within the provider's envelope, `log_line_prefix`
  keeping a timestamp and `%u`, `log_min_messages` at most `log` while the
  switch is on, the switch off refused while a logical slot or a
  replication role exists; the master user's `SET` on `log_min_messages`
  revoked in the edit turning the switch on, granted back turning it off.
  The switch is `pending` while one of its lines waits for a restart.
- **An edit** (`set-param`, the GM's `params`, `enable-extension`): the
  setting on the modifiable list (`model.modifiable_setting`, for the
  server's live set and extensions), its value within the node's knob
  envelope (the loader's rule), a preload from `model.PRELOAD_LIBRARIES`,
  and shared memory (`shared_buffers` plus `wal_buffers`) within half the
  type's memory; refused with nothing written otherwise. Then the include
  rewritten and reloaded; a value PostgreSQL refuses puts the previous
  include back. A static setting leaves `pending_restart` in
  `pg_settings`, read back, never kept: the server's final status is
  `pending reboot` while any setting of the set is pending.
- **Extensions** from `model.EXTENSION_ALLOWLIST` (no `pg_cron`, spec
  D689), created as `postgres` in the database named, `postgres` when none
  (the server's default one); one that needs a preload is added to the
  set's `shared_preload_libraries`, and one that cannot be created before
  it is loaded (`pgaudit`) waits, created by `server_state` once a reboot
  has loaded it.
- **The hooks**: `initialize` writes the scenario's set and extensions
  once a game (its id in the include), applying a static setting the
  running server does not hold yet by a restart (`gm-restart-db`), then
  plants the scenario's `pending` settings with a reload, never a restart:
  in a real game once `inject` has run (stage `injected` or later), in a
  fake one after the clean restart, which would otherwise apply them.
  `server_state` reads the include and `pg_settings` (W2 §4.6);
  `before_resize` recomputes the formulas for the new type and writes
  them, or refuses a downsize whose shared memory won't fit.
"""

import datetime
import json
import re
import shlex
from dataclasses import dataclass, field

from . import fogbank, localimpl, model, requests
from .model import GmError

PARAMS_PATH = "/etc/fogbank/params.conf"
PARAMS_DIR = "/etc/fogbank"
HEADER = "# Fogbank Cloud: the parameter set, written by the provider only (DO NOT TAMPER)"
ALTER_SYSTEM_LINE = "allow_alter_system = off"
MARK = "# fogbank: "
FORMULA_MARK = "  # fogbank: "
GM_MARK = "  # gm: "
PROVIDER_MARK = "  # provider: "    # the provider's own lines (v1.3 capture W2 §2.2)
SWITCH_TAG, DEFAULT_TAG = "switch", "default"
# What the replication switch writes (v1.3 master spec 6.1; capture W2 §2.2).
SWITCH_ON_LINES = (("wal_level", "logical"), ("max_wal_senders", "10"),
                   ("max_replication_slots", "10"))
SWITCH_OFF_LINES = (("wal_level", "replica"),)
SWITCH = model.REPLICATION_SWITCH
MASTER_GROUP = "fogbank_admin"      # the master user's group, which holds its SET grants
LOG_MIN_MESSAGES = "log_min_messages"
LOG_LINE_PREFIX = "log_line_prefix"
PREFIX_REFUSAL = "log_line_prefix must keep %m or %t, and %u, on a managed server"
WAITING = "waiting"
DEFAULT_DATABASE = "postgres"
MASTER_USER = "admin"
MANAGED_DB = model.MANAGED_DB
RESTART_DB = "/usr/local/sbin/gm-restart-db"
# What can't apply until a restart, and so stays pending: never an error of the file.
NOT_APPLIED = "setting could not be applied"
# Extensions `CREATE EXTENSION` refuses until their library is preloaded.
CREATE_NEEDS_PRELOAD = ("pgaudit",)
# What a managed service's master user gets on an extension beyond its
# predefined roles (pg_monitor reads pg_buffercache, pg_stat_scan_tables
# runs pgstattuple): pg_stat_statements' reset.
EXTENSION_GRANTS = {"pg_stat_statements": ("pg_stat_statements_reset",)}
STATUS_TIMEOUT = 60
AVAILABLE, MODIFYING, PENDING_REBOOT = "available", "modifying", "pending reboot"
_MIB = 1024 ** 2
_LINE_RE = re.compile(
    r"^([a-z_][a-z0-9_.]*) = '((?:[^']|'')*)'(?:  # (fogbank|gm|provider): (.*))?$")
_NUMBER_RE = re.compile(r"^-?[0-9]+(?:\.[0-9]+)?$")


# --- The include (the provider's writer) ------------------------------------------

@dataclass
class Include:
    """The include as the provider's writer holds it."""
    game: str = None
    type: str = None
    pending_planted: bool = False
    params: list = field(default_factory=list)       # [[name, value as set]], in order
    extensions: list = field(default_factory=list)   # [[name, database or None, waiting]]
    gm: list = field(default_factory=list)           # [[name, value, tag]]: the fill's lines
    provider: list = field(default_factory=list)     # [[name, value, tag]]: the provider's own

    def value(self, name):
        return next((v for n, v in self.params if n == name), None)

    def set(self, name, value):
        for item in self.params:
            if item[0] == name:
                item[1] = value
                return
        self.params.append([name, value])

    def copy(self):
        return Include(self.game, self.type, self.pending_planted,
                       [list(p) for p in self.params], [list(e) for e in self.extensions],
                       [list(g) for g in self.gm], [list(p) for p in self.provider])


def _quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def _as_set(text):
    """A value read back: a number when it is one (as YAML gave it), else the text."""
    if _NUMBER_RE.match(text):
        return int(text) if "." not in text else float(text)
    return text


def _text_value(value):
    if isinstance(value, bool):
        return "on" if value else "off"
    return str(value)


def computed(value, stype):
    """A set value for the type: a formula evaluated (master spec 7.4), else itself."""
    return fogbank.evaluate(value, stype) if fogbank.is_formula(value) else value


def parse_include(text):
    """The include's Include; lines it does not know are dropped (the file
    is the provider's alone)."""
    inc = Include()
    for line in (text or "").splitlines():
        if line.startswith(MARK):
            word, _, rest = line[len(MARK):].partition(" ")
            if word == "game":
                inc.game = rest.strip() or None
            elif word == "type":
                inc.type = rest.strip() or None
            elif word == "pending" and rest.strip() == "planted":
                inc.pending_planted = True
            elif word == "extension":
                parts = rest.split()
                if parts:
                    database = parts[1] if len(parts) > 1 and parts[1] != "-" else None
                    inc.extensions.append([parts[0], database, WAITING in parts[2:]])
            continue
        m = _LINE_RE.match(line)
        if m is None or m.group(1) == "allow_alter_system":
            continue
        name, value = m.group(1), m.group(2).replace("''", "'")
        if m.group(3) == "gm":
            inc.gm.append([name, value, m.group(4)])
        elif m.group(3) == "provider":
            inc.provider.append([name, value, m.group(4)])
        elif m.group(3) == "fogbank":
            inc.params.append([name, m.group(4)])
        else:
            inc.params.append([name, _as_set(value)])
    return inc


def include_text(inc, stype):
    """The include's text, its formulas computed for `stype` (the type
    recorded with them): the marks, the provider's lines, the set, the GM
    lines last (v1.3 capture W2 §2.2), so the set wins over the provider's
    defaults and the GM's fill over all."""
    lines = [HEADER, ALTER_SYSTEM_LINE]
    if inc.game:
        lines.append(f"{MARK}game {inc.game}")
    lines.append(f"{MARK}type {stype}")
    if inc.pending_planted:
        lines.append(f"{MARK}pending planted")
    for name, database, waiting in inc.extensions:
        lines.append(f"{MARK}extension {name} {database or '-'}" + (f" {WAITING}" if waiting
                                                                    else ""))
    for name, value, tag in inc.provider:
        lines.append(f"{name} = {_quote(value)}{PROVIDER_MARK}{tag}")
    for name, value in inc.params:
        if fogbank.is_formula(value):
            lines.append(f"{name} = {_quote(computed(value, stype))}{FORMULA_MARK}{value}")
        else:
            lines.append(f"{name} = {_quote(_text_value(value))}")
    for name, value, tag in inc.gm:
        lines.append(f"{name} = {_quote(value)}{GM_MARK}{tag}")
    return "\n".join(lines) + "\n"


# --- The server, as the provider reaches it -------------------------------------------

@dataclass
class Status:
    """What one session reads of the server."""
    include: Include
    text: str                       # the include as read ("" when absent)
    pending: set                    # pg_settings' pending_restart names
    errors: list                    # (name, error) of the include's lines PostgreSQL refuses
    settings: dict                  # {name: bytes or text}: STATUS_SETTINGS as running
    databases: list
    logs: list                      # [{file, bytes, modified (UTC)}], oldest first
    log_dir: str                    # the log directory's absolute path
    slots: list = field(default_factory=list)   # [{slot, type, database, active,
                                                #   retained_bytes, wal_status}], temporary none
    roles: list = field(default_factory=list)   # the replication roles (fogbank_repl_%), by name


STATUS_SETTINGS = ("shared_buffers", "wal_buffers", "shared_preload_libraries")
REPLICATION_ROLE_PREFIX = "fogbank_repl_"
_ROLE_LIKE = REPLICATION_ROLE_PREFIX.replace("_", "\\_") + "%"
_PG_UNITS = {"B": 1, "kB": 1024, "8kB": 8192, "16kB": 16384, "MB": _MIB, "16MB": 16 * _MIB}


def status_sql():
    """One JSON line: the include, the pending names, the include's
    errors, the settings shared memory reads, the databases, the log
    files (pg_ls_logdir()'s, missing directory none); the slots but
    temporary ones and the provider's replication roles (v1.3 capture W2
    §2.2, §2.7)."""
    from .inject import UNSEEN_SQL
    names = ", ".join(_quote(n) for n in STATUS_SETTINGS)
    logdir = ("CASE WHEN pg_catalog.current_setting('log_directory') LIKE '/%' "
              "THEN pg_catalog.current_setting('log_directory') ELSE "
              "pg_catalog.current_setting('data_directory') || '/' || "
              "pg_catalog.current_setting('log_directory') END")
    return (UNSEEN_SQL + "SELECT pg_catalog.json_build_object("
            f"'include', pg_catalog.pg_read_file({_quote(PARAMS_PATH)}, true), "
            "'pending', (SELECT COALESCE(pg_catalog.json_agg(name ORDER BY name), '[]') "
            "FROM pg_catalog.pg_settings WHERE pending_restart), "
            "'errors', (SELECT COALESCE(pg_catalog.json_agg(pg_catalog.json_build_array(name, "
            "error) ORDER BY seqno), '[]') FROM pg_catalog.pg_file_settings "
            "WHERE sourcefile LIKE '%/fogbank/params.conf' AND error IS NOT NULL), "
            "'settings', (SELECT pg_catalog.json_object_agg(name, pg_catalog.json_build_array("
            f"setting, unit)) FROM pg_catalog.pg_settings WHERE name IN ({names})), "
            "'databases', (SELECT COALESCE(pg_catalog.json_agg(datname ORDER BY datname), '[]') "
            "FROM pg_catalog.pg_database WHERE NOT datistemplate), "
            f"'log_dir', {logdir}, "
            "'slots', (SELECT COALESCE(pg_catalog.json_agg(pg_catalog.json_build_object("
            "'slot', slot_name, 'type', slot_type, 'database', database, 'active', active, "
            "'retained_bytes', CASE WHEN restart_lsn IS NULL THEN NULL ELSE "
            "pg_catalog.pg_wal_lsn_diff(CASE WHEN pg_catalog.pg_is_in_recovery() "
            "THEN pg_catalog.pg_last_wal_replay_lsn() ELSE pg_catalog.pg_current_wal_lsn() END, "
            "restart_lsn)::bigint END, 'wal_status', wal_status) ORDER BY slot_name), '[]') "
            "FROM pg_catalog.pg_replication_slots WHERE NOT temporary), "
            "'roles', (SELECT COALESCE(pg_catalog.json_agg(rolname ORDER BY rolname), '[]') "
            f"FROM pg_catalog.pg_roles WHERE rolname LIKE {_quote(_ROLE_LIKE)} "
            "AND rolreplication), "
            "'logs', (SELECT COALESCE(pg_catalog.json_agg(pg_catalog.json_build_object("
            "'file', f, 'bytes', s.size, 'modified', pg_catalog.to_char(s.modification AT TIME "
            "ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS')) ORDER BY s.modification, f), '[]') "
            f"FROM pg_catalog.pg_ls_dir({logdir}, true, false) AS d(f), "
            f"LATERAL pg_catalog.pg_stat_file({logdir} || '/' || f, true) AS s "
            "WHERE f NOT LIKE '.%' AND NOT s.isdir));\n")


def _bytes_of(setting, unit):
    try:
        return int(setting) * _PG_UNITS.get(unit or "B", 1)
    except (TypeError, ValueError):
        return None


def parse_status(text):
    line = next((ln for ln in reversed((text or "").splitlines()) if ln.startswith("{")), None)
    if line is None:
        raise GmError("the server's status: no answer from psql")
    data = json.loads(line)
    settings = {}
    for name, (setting, unit) in (data.get("settings") or {}).items():
        settings[name] = _bytes_of(setting, unit) if unit else setting
    include = data.get("include") or ""
    return Status(parse_include(include), include, set(data.get("pending") or []),
                  [tuple(e) for e in data.get("errors") or []], settings,
                  list(data.get("databases") or []), list(data.get("logs") or []),
                  data.get("log_dir") or "", list(data.get("slots") or []),
                  list(data.get("roles") or []))


def reload_line(paths):
    """Root's line reloading PostgreSQL; `paths`: the server's `(bin, data)`,
    from its pin (localimpl.pg_paths, capture W1 §2.3)."""
    pg_bin, pg_data = paths
    return f"runuser -u postgres -- {pg_bin}/pg_ctl reload -s -D {pg_data}\n"


def write_script(paths):
    """Root's script writing the include from stdin (a temporary file in
    its directory, renamed over it, root:root 0644), then reloading."""
    return (f"set -eu\nd={PARAMS_DIR}\n"
            't=$(mktemp "$d/.params.XXXXXX")\n'
            'cat > "$t" && chmod 0644 "$t" && mv -f "$t" "$d/params.conf" || '
            '{ rm -f "$t"; exit 1; }\n'
            + reload_line(paths) + "sleep 1\n")


class Server:
    """A managed server reached through `ctx.exec` (the tests replace it,
    `server_for`)."""

    def __init__(self, ctx):
        self.ctx = ctx

    def _check(self, result, what):
        if result.returncode != 0:
            err = result.stderr or ""
            err = err.decode("utf-8", "replace") if isinstance(err, bytes) else err
            detail = " ".join(err.split()) or f"exit {result.returncode}"
            raise GmError(f"{self.ctx.server}: {what}: {detail}")
        return result

    def status(self):
        r = self._check(self.ctx.exec(self.ctx.server, "postgres", status_sql(),
                                      argv=("psql", "-X", "-q", "-A", "-t", "-v",
                                            "ON_ERROR_STOP=1", "-d", DEFAULT_DATABASE)),
                        "reading its status")
        return parse_status(r.stdout)

    def write(self, text):
        paths = localimpl.pg_paths(self.ctx.impl, self.ctx.server, self.ctx.scenario)
        self._check(self.ctx.exec(self.ctx.server, "root", text.encode("utf-8"),
                                  argv=("sh", "-c", write_script(paths))),
                    "writing its parameter set")

    def restart(self):
        self._check(self.ctx.exec(self.ctx.server, "root", "", argv=(RESTART_DB,),
                                  timeout=STATUS_TIMEOUT + 30),
                    "restarting PostgreSQL")

    def sql(self, sql, database):
        from .inject import UNSEEN_SQL
        return self.ctx.exec(self.ctx.server, "postgres", UNSEEN_SQL + sql,
                             argv=("psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", database))

    def read_log(self, path):
        r = self._check(self.ctx.exec(self.ctx.server, "root", b"", argv=("cat", "--", path)),
                        f"reading {path}")
        return r.stdout

    def deliver(self, data, script):
        return self.ctx.exec(self.ctx.bastion, "player", data, argv=("sh", "-c", script))


def server_for(ctx):
    return Server(ctx)


# --- Validation (master spec 7.4) ------------------------------------------------------

def _provider_block(inc):
    """The live set and extensions as model.modifiable_setting reads a
    provider: block."""
    return {"extensions": [name for name, _, _ in inc.extensions],
            "parameters": {"set": {name: value for name, value in inc.params}}}


def _knobs(node):
    return {k.get("setting"): k for k in node.get("knobs") or [] if isinstance(k, dict)}


def _bound_text(envelope):
    if "allowed" in envelope:
        return "one of " + ", ".join(_text_value(v) for v in envelope["allowed"])
    lo, hi = model._bound(envelope, "min"), model._bound(envelope, "max")
    if lo is not None and hi is not None:
        return f"from {_text_value(lo)} to {_text_value(hi)}"
    return f"at least {_text_value(lo)}" if lo is not None else f"at most {_text_value(hi)}"


def _libraries(value):
    return [lib.strip() for lib in str(value or "").split(",") if lib.strip()]


def check_setting(node, inc, name, value, stype):
    """`requests.Refusal` when `name = value` may not be set: off the list,
    outside the grammar, a preload off the list, outside the envelope."""
    if not model.modifiable_setting(name, _provider_block(inc)):
        raise requests.Refusal(f"{name} is not modifiable")
    try:
        value_now = computed(value, stype)
    except fogbank.FogbankError as exc:
        raise requests.Refusal(str(exc)) from None
    if name == "shared_preload_libraries":
        for lib in _libraries(value_now):
            if lib not in model.PRELOAD_LIBRARIES:
                raise requests.Refusal(f"shared_preload_libraries: {lib} is not one of "
                                       f"{', '.join(model.PRELOAD_LIBRARIES)}")
    envelope = (_knobs(node).get(name) or {}).get("envelope")
    if isinstance(envelope, dict) and model._outside_envelope(value_now, envelope):
        raise requests.Refusal(f"{name}: {_bound_text(envelope)}")


def _memory(value):
    """Bytes of a shared_buffers or wal_buffers value (a bare number: 8kB blocks)."""
    kind, amount = model.pg_value(value)
    if kind == "memory":
        return int(amount)
    if kind == "num":
        return int(amount) * 8192
    return None


def shared_memory(inc, stype, running):
    """shared_buffers plus wal_buffers, in bytes, for `stype`: the set's
    values, else the running ones; wal_buffers -1 as PostgreSQL sizes it
    (1/32 of shared_buffers, from 64kB to a 16MB segment)."""
    sb = inc.value("shared_buffers")
    sb = _memory(computed(sb, stype)) if sb is not None else running.get("shared_buffers")
    wb = inc.value("wal_buffers")
    if wb is not None:
        wb = computed(wb, stype)
        wb = None if model.pg_equal(wb, -1) else _memory(wb)
    else:
        wb = running.get("wal_buffers")
    sb = sb or 0
    if wb is None:
        wb = min(max(sb // 32, 64 * 1024), 16 * _MIB)
    return sb + wb


def check_shared_memory(inc, stype, running):
    half = fogbank.ladder()[stype].memory_mib * _MIB // 2
    if shared_memory(inc, stype, running) > half:
        raise requests.Refusal(f"shared_buffers plus wal_buffers: at most {half // _MIB}MB at "
                               f"{stype}")


# --- The replication switch and the log rules (v1.3 master spec 6.1, 6.4; W2 §2.2, §2.3) ---

def _storage(node):
    return ((node.get("provider") or {}).get("storage") or {}).get("size")


def _engine(ctx):
    return localimpl.node_engine(ctx.impl, ctx.server, ctx.scenario)


def provider_lines(inc, storage, engine):
    """The provider's lines for the set `inc` holds (W2 §2.2): the default
    prefix as it stands (written once, by `initialize`), then the switch's
    lines, then, while the switch is on, each slot bound's default the set
    names no value for. `engine` a callable giving the node's engine id."""
    kept = [list(p) for p in inc.provider if p[2] == DEFAULT_TAG and p[0] == LOG_LINE_PREFIX]
    switch = inc.value(SWITCH)
    if switch is None:
        return kept
    if not model.switch_on(switch):
        return kept + [[n, v, SWITCH_TAG] for n, v in SWITCH_OFF_LINES]
    lines = kept + [[n, v, SWITCH_TAG] for n, v in SWITCH_ON_LINES]
    if inc.value(model.SLOT_KEEP_SIZE) is None:
        lines.append([model.SLOT_KEEP_SIZE, f"{model.parse_size(storage) // 4 // _MIB}MB",
                      DEFAULT_TAG])
    if inc.value(model.SLOT_IDLE_TIMEOUT) is None \
            and model._engine_key(engine()) >= model._engine_key(model.SLOT_IDLE_TIMEOUT_SINCE):
        lines.append([model.SLOT_IDLE_TIMEOUT, "1d", DEFAULT_TAG])
    return lines


def _with_provider_lines(ctx, inc):
    inc.provider = provider_lines(inc, _storage(ctx.node), lambda: _engine(ctx))
    return inc


def switch_state(st):
    """`applied`, or `pending` while a name of the switch's lines waits for
    a restart (the switch itself is a placeholder PostgreSQL never marks)."""
    names = {n for n, _, tag in st.include.provider if tag == SWITCH_TAG}
    return "pending" if names & st.pending else "applied"


def pending_names(st):
    """The set's names pending a reboot, the switch counted by its lines."""
    pending = {name for name, _ in st.include.params} & st.pending
    if st.include.value(SWITCH) is not None and switch_state(st) == "pending":
        pending.add(SWITCH)
    return pending


def check_replication(ctx, st, after, settings):
    """`requests.Refusal` for an edit of `settings` the switch's envelope,
    the log rules or the server's slots and roles refuse (W2 §2.2, §2.3),
    judging the set as the edit would leave it (`after`)."""
    for name, value in settings.items():
        if name in (SWITCH, model.SLOT_KEEP_SIZE, model.SLOT_IDLE_TIMEOUT):
            engine = _engine(ctx) if name == model.SLOT_IDLE_TIMEOUT else None
            problem = model.replication_setting_problem(name, value, engine, _storage(ctx.node))
            if problem is not None:
                raise requests.Refusal(f"{name}: {_text_value(value)} {problem}")
    if LOG_LINE_PREFIX in settings and model.log_prefix_problem(settings[LOG_LINE_PREFIX]):
        raise requests.Refusal(PREFIX_REFUSAL)
    switch = after.value(SWITCH)
    level = after.value(LOG_MIN_MESSAGES)
    if switch is not None and model.switch_on(switch) and level is not None \
            and model.log_min_messages_problem(level) is not None:
        if LOG_MIN_MESSAGES in settings:
            raise requests.Refusal(f"{LOG_MIN_MESSAGES}: at most log while logical replication "
                                   "is on")
        if SWITCH in settings:
            raise requests.Refusal(f"{LOG_MIN_MESSAGES} is {_text_value(level)}, above log: set "
                                   "it to log or below before turning logical replication on")
    if SWITCH in settings and not model.switch_on(settings[SWITCH]):
        if any(s.get("type") == "logical" for s in st.slots):
            raise requests.Refusal(f"logical slots exist on {ctx.server}: drop them first")
        if st.roles:
            raise requests.Refusal(f"replication roles exist on {ctx.server}: drop them first")


def master_set_sql(on):
    """The master user's SET on log_min_messages: revoked while the switch is
    on, granted back (no grant option) when it is off (W2 §2.3)."""
    if on:
        return f"REVOKE SET ON PARAMETER {LOG_MIN_MESSAGES} FROM {MASTER_GROUP};\n"
    return f"GRANT SET ON PARAMETER {LOG_MIN_MESSAGES} TO {MASTER_GROUP};\n"


def _master_set(server, on):
    r = server.sql(master_set_sql(on), DEFAULT_DATABASE)
    if r.returncode != 0:
        from .inject import psql_error_line
        raise GmError(f"{'REVOKE' if on else 'GRANT'} SET ON PARAMETER {LOG_MIN_MESSAGES}: "
                      f"{psql_error_line(r)}")


# --- Applying a set --------------------------------------------------------------------

def _apply(server, before, after, stype):
    """Write `after`, reload; the status read back. A line PostgreSQL
    refuses (not one waiting for a restart) puts `before` back and refuses."""
    server.write(include_text(after, stype))
    st = server.status()
    bad = [(n, e) for n, e in st.errors if not (e == NOT_APPLIED and n in st.pending)
           and n != "allow_alter_system"]
    if bad:
        server.write(before)
        name, _ = bad[0]
        raise requests.Refusal(f"{name}: {after.value(name)} is not a valid value")
    return st


def _final_status(ctx, st):
    pending = pending_names(st)
    ctx.status(PENDING_REBOOT if pending else AVAILABLE)
    return pending


def _set(ctx, settings):
    """Set each `name = value` of `settings` (an ordered mapping); the outcome."""
    server = server_for(ctx)
    st = server.status()
    after = st.include.copy()
    for name, value in settings.items():
        check_setting(ctx.node, after, name, value, ctx.type)
        after.set(name, value)
    check_replication(ctx, st, after, settings)
    check_shared_memory(after, ctx.type, st.settings)
    _with_provider_lines(ctx, after)
    names = ", ".join(settings)
    ctx.status(MODIFYING, f"modifying {names}")
    try:
        st = _apply(server, st.text, after, ctx.type)
        if SWITCH in settings:
            _master_set(server, model.switch_on(settings[SWITCH]))
    except BaseException:
        ctx.status(PENDING_REBOOT if pending_names(st) else AVAILABLE)
        raise
    pending = _final_status(ctx, st)
    if len(settings) == 1:
        (name, value), = settings.items()
        return requests.done(f"{name} set to {value}"
                             + (", pending reboot" if name in pending else ""))
    waiting = [n for n in settings if n in pending]
    return requests.done(f"{len(settings)} parameters set: {names}"
                         + (f"; pending reboot: {', '.join(waiting)}" if waiting else ""))


def set_param(ctx, request):
    """`set-param <server> <setting> <value>` (master spec 7.4)."""
    return _set(ctx, {request.args.get("setting"): request.args.get("value")})


def set_params(ctx, request):
    """The GM's `params <server> <file>` (spec D700): its `set` as one edit;
    one setting is exactly `set_param`'s request (spec D712)."""
    settings = request.args.get("set")
    if not isinstance(settings, dict) or not settings:
        raise requests.Refusal("params: an empty set")
    return _set(ctx, dict(settings))


# --- Extensions (master spec 7.5) ------------------------------------------------------

def create_extension_sql(name):
    sql = [f'CREATE EXTENSION IF NOT EXISTS "{name}";']
    for function in EXTENSION_GRANTS.get(name, ()):
        sql.append(
            "DO $gm$ DECLARE f regprocedure; BEGIN FOR f IN SELECT p.oid::regprocedure "
            "FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_depend d ON d.objid = p.oid "
            "AND d.classid = 'pg_catalog.pg_proc'::regclass AND d.deptype = 'e' "
            "JOIN pg_catalog.pg_extension e ON e.oid = d.refobjid "
            f"WHERE e.extname = {_quote(name)} AND p.proname = {_quote(function)} "
            f"LOOP EXECUTE pg_catalog.format('GRANT EXECUTE ON FUNCTION %s TO %I', f, "
            f"{_quote(MASTER_USER)}); END LOOP; END $gm$;")
    return "\n".join(sql) + "\n"


def _preloads(inc, running):
    value = inc.value("shared_preload_libraries")
    return _libraries(value if value is not None else running.get("shared_preload_libraries"))


def _create(server, name, database):
    r = server.sql(create_extension_sql(name), database or DEFAULT_DATABASE)
    if r.returncode != 0:
        from .inject import psql_error_line
        raise GmError(f"CREATE EXTENSION {name} in {database or DEFAULT_DATABASE}: "
                      f"{psql_error_line(r)}")


def enable_extension(ctx, request):
    """`enable-extension <server> <extension> [<database>]` (master spec 7.5)."""
    name, database = request.args.get("extension"), request.args.get("database")
    if name not in model.EXTENSION_ALLOWLIST:
        raise requests.Refusal(f"{name} is not on the allowlist "
                               f"({', '.join(model.EXTENSION_ALLOWLIST)})")
    server = server_for(ctx)
    st = server.status()
    if database is not None and database not in st.databases:
        raise requests.Refusal(f"{database} is not a database of {ctx.server}")
    if any(n == name and d == database for n, d, _ in st.include.extensions):
        raise requests.Refusal(f"{name} is already enabled"
                               + (f" in {database}" if database else ""))
    after = st.include.copy()
    preloads = _preloads(after, st.settings)
    if name in model.PRELOAD_LIBRARIES and name not in preloads:
        after.set("shared_preload_libraries", ", ".join(preloads + [name]))
    check_shared_memory(after, ctx.type, st.settings)
    loaded = name in _libraries(st.settings.get("shared_preload_libraries"))
    waiting = name in CREATE_NEEDS_PRELOAD and not loaded
    after.extensions.append([name, database, waiting])
    ctx.status(MODIFYING, f"enabling {name}")
    try:
        if not waiting:
            _create(server, name, database)
        st = _apply(server, st.text, after, ctx.type)
    except BaseException:
        ctx.status(PENDING_REBOOT if pending_names(st) else AVAILABLE)
        raise
    pending = _final_status(ctx, st)
    where = f" in {database}" if database else ""
    if waiting or "shared_preload_libraries" in pending:
        return requests.done(f"{name} enabled{where}, pending reboot")
    return requests.done(f"{name} enabled{where}")


# --- The hooks (W2 §7) -----------------------------------------------------------------

_WRITTEN = set()            # (local implementation, server, game id): the set written
_OTHER_TYPE = {}            # (local implementation, server) -> the include's type last seen
                            #   differing from the server's


def _scenario_parameters(node):
    return (node.get("provider") or {}).get("parameters") or {}


def planting_due(ctx):
    """Whether the scenario's pending settings may be planted now: in a fake
    game after the clean restart (which would apply them), else once
    `inject` has run."""
    st = localimpl.read_state(ctx.ldir) or {}
    if localimpl.is_fake(ctx.impl):
        return (st.get("clean_restart") or {}).get("outcome") == "ok"
    return st.get("stage") not in (None, "deployed", "data-loaded")


def initialize(ctx):
    """The scenario's set, pending settings and extensions (W2 §7): True
    once all are in place for this game."""
    game = ctx.impl["game_id"]
    key = (str(ctx.ldir), ctx.server, game)
    params = _scenario_parameters(ctx.node)
    pending = dict(params.get("pending") or {})
    if key in _WRITTEN and not planting_due(ctx):
        return False
    server = server_for(ctx)
    st = server.status()
    inc = st.include
    if inc.game != game:
        loaded = _libraries(st.settings.get("shared_preload_libraries"))
        fresh = Include(game=game, params=[[n, v] for n, v in (params.get("set") or {}).items()],
                        extensions=[[e, None, e in CREATE_NEEDS_PRELOAD and e not in loaded]
                                    for e in (ctx.node.get("provider") or {}).get("extensions")
                                    or []],
                        gm=inc.gm)
        if fresh.value(LOG_LINE_PREFIX) is None:
            # the provider's default prefix, written once a game (W2 §2.2)
            fresh.provider = [[LOG_LINE_PREFIX, model.DEFAULT_LOG_LINE_PREFIX, DEFAULT_TAG]]
        _with_provider_lines(ctx, fresh)
        for name, _, waiting in fresh.extensions:
            if not waiting:
                _create(server, name, None)
        st = _apply(server, st.text, fresh, ctx.type)
        if pending_names(st):
            server.restart()
            st = server.status()
        if fresh.value(SWITCH) is not None:
            _master_set(server, model.switch_on(fresh.value(SWITCH)))
        inc = st.include
    _WRITTEN.add(key)
    if not pending or inc.pending_planted:
        return True
    if not planting_due(ctx):
        return False
    after = inc.copy()
    for name, value in pending.items():
        after.set(name, value)
    after.pending_planted = True
    _with_provider_lines(ctx, after)
    _apply(server, st.text, after, ctx.type)
    if SWITCH in pending:
        _master_set(server, model.switch_on(pending[SWITCH]))
    return True


def _resolve_waiting(server, st, stype):
    """Create each waiting extension its library now loads; the status after."""
    loaded = _libraries(st.settings.get("shared_preload_libraries"))
    ready = [e for e in st.include.extensions if e[2] and e[0] in loaded]
    if not ready:
        return st
    after = st.include.copy()
    for name, database, _ in ready:
        _create(server, name, database)
        for item in after.extensions:
            if item[0] == name and item[1] == database:
                item[2] = False
    return _apply(server, st.text, after, stype)


def server_state(ctx):
    """W2 §4.6's mapping, read from the include and pg_settings. A set
    whose formulas were computed for another type (a resize rolled back)
    is recomputed for the current one first."""
    server = server_for(ctx)
    st = server.status()
    key = (str(ctx.ldir), ctx.server)
    other = st.include.type if st.include.game and st.include.type not in (None, ctx.type) \
        else None
    if other is not None and _OTHER_TYPE.get(key) == other:
        # seen twice, a sampling round apart: no resize in flight (before_resize writes the
        # new type just before the update relabels the service)
        st = _apply(server, st.text, st.include, ctx.type)
        other = None
    _OTHER_TYPE[key] = other
    st = _resolve_waiting(server, st, ctx.type)
    parameters = []
    pending = pending_names(st)
    for name, value in st.include.params:
        parameters.append({"name": name, "value": value, "computed": computed(value, ctx.type),
                           "context": "static" if name in model.STATIC_SETTINGS else "dynamic",
                           "state": "pending" if name in pending else "applied"})
    return {"parameters": parameters,
            "pending_reboot": [p["name"] for p in parameters if p["state"] == "pending"],
            "extensions": [{"name": n, "database": d} for n, d, _ in st.include.extensions],
            "logs": [log_entry(ctx, entry) for entry in st.logs]}


# --- The GM's lines (master spec 6.9; spec D694) ---------------------------------------

FILL_TAG = "fill"


def is_managed(node):
    """Whether a scenario node is a managed-db server."""
    return model.is_server(node) and (node.get("provider") or {}).get("kind") == MANAGED_DB


def _gm_filter(names, tag):
    """The grep keeping every line but `names`' GM-marked lines of `tag`."""
    pattern = "^(" + "|".join(re.escape(n) for n in names) + ") = .*" + re.escape(GM_MARK + tag) + "$"
    return f'{{ grep -v -E {shlex.quote(pattern)} "$f" || [ $? -eq 1 ]; }}'


def _gm_script(body, paths):
    return (f"set -eu\nf={PARAMS_PATH}\n"
            f't=$(mktemp "{PARAMS_DIR}/.params.XXXXXX")\n'
            f'if {{ {body}; }} > "$t" && chmod 0644 "$t" && mv -f "$t" "$f"; then :; '
            'else rm -f "$t"; exit 1; fi\n' + reload_line(paths))


def gm_lines_script(settings, paths, tag=FILL_TAG):
    """Root's script writing `settings` ({name: value}) as GM-marked lines
    at the end of the include (each replacing its own earlier one), then
    reloading: the fill's server settings on a managed-db server, where
    ALTER SYSTEM is off (spec D694). The provider's lines are kept.
    `paths`: the server's `(bin, data)` (localimpl.pg_paths)."""
    lines = "".join(f"{name} = {_quote(value)}{GM_MARK}{tag}\n" for name, value in settings.items())
    return _gm_script(f"{_gm_filter(list(settings), tag)}; printf '%s' {shlex.quote(lines)}",
                      paths)


def gm_lines_removal_script(names, paths, tag=FILL_TAG):
    """Root's script removing `names`' GM-marked lines of `tag`, then reloading."""
    return _gm_script(_gm_filter(list(names), tag), paths)


# --- Logs (master spec 7.6) -----------------------------------------------------------

LOGS_DIR = "fogbank-logs"           # in the player's home on the bastion
PLAYER_HOME = "/home/player"


def log_entry(ctx, entry):
    """A log file as the state lists it (W2 §4.6): its time in game time."""
    from .render import game_zone
    moment = datetime.datetime.fromisoformat(entry["modified"]).replace(tzinfo=datetime.timezone.utc)
    return {"file": entry["file"], "bytes": entry["bytes"],
            "modified": moment.astimezone(game_zone(ctx.impl)).isoformat(timespec="seconds")}


def deliver_script(server, name):
    """The player's script on the bastion: the file from stdin into
    ~/fogbank-logs/<server>/<name> (a temporary file there, renamed),
    0644; run as `player`, so it is the player's and goes nowhere the
    player may not write."""
    d = shlex.quote(f"{PLAYER_HOME}/{LOGS_DIR}/{server}")
    return (f"set -eu\numask 022\nd={d}\nmkdir -p \"$d\"\n"
            't=$(mktemp "$d/.download.XXXXXX")\n'
            f'cat > "$t" && chmod 0644 "$t" && mv -f "$t" "$d/{name}" || '
            '{ rm -f "$t"; exit 1; }\n')


def download_log(ctx, request):
    """`logs <server> --download <file>` (master spec 7.6): one of the
    server's log files, as pg_ls_logdir() lists it, copied into
    ~/fogbank-logs/<server>/ on the bastion, owned by `player`."""
    name = request.args.get("file")
    server = server_for(ctx)
    st = server.status()
    if name not in [entry["file"] for entry in st.logs]:
        raise requests.Refusal(f"{name} is not a log file of {ctx.server}")
    data = server.read_log(f"{st.log_dir.rstrip('/')}/{name}")
    r = server.deliver(data, deliver_script(ctx.server, name))
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace") if isinstance(r.stderr, bytes) else r.stderr
        raise GmError(f"{ctx.bastion}: writing ~/{LOGS_DIR}/{ctx.server}/{name}: "
                      f"{' '.join((err or '').split()) or f'exit {r.returncode}'}")
    return requests.done(f"downloaded to ~/{LOGS_DIR}/{ctx.server}/{name} ({len(data)} bytes)")


def before_resize(ctx, new_type):
    """The formulas recomputed for `new_type` and written before the
    update (master spec 6.8 step 2), or a refusal for a downsize whose
    shared memory won't fit, nothing written."""
    server = server_for(ctx)
    st = server.status()
    check_shared_memory(st.include, new_type, st.settings)
    server.write(include_text(st.include, new_type))
