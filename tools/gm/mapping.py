"""`gmctl mapping`: a schema mission's mapping and its expected figures (v1.2
master spec 8.3; capture W3 §16 of specs/versions/v1.2/panel-interfaces.md,
spec D797).

- **The source**, `mapping/v<n>.yaml`, one per version: the players'
  columns plus GM-only keys never rendered (`databases`, a table's `key`,
  a row's `sql`, `added_tables`). `check_source` is the loader's check of
  them (§16.1).
- **The handout** (§16.2): `render` writes each source's Markdown, v1 to
  `player/mapping-v1.md` (a bastion seed file), each later one to
  `player/scheduled/mapping-v<n>.md` (a scheduled handout). Pure
  formatting, never edited by hand; its last line is the digest of the
  source's bytes, and `check_handouts` (the loader) refuses a handout
  whose digest is not its source's. `check_seed` (the loader) refuses a
  scenario with sources whose bastion does not map `mapping-v1.md:
  player/mapping-v1.md` (spec D806).
- **The revision's summary**: `revision(a, b)`, per table the rows added,
  removed and changed (a row's identity: its `new_field`, else its
  `old_field`; changed: one of the players' columns differs), and the
  tables added and dropped.
- **The checksum** (§16.3): `CHECKSUM_SQL`, the one text the standard
  `rows-match.sh` shares, run on a session with `CHECKSUM_SETTINGS`.
- **The reference migration** (§16.4): `reference` runs on the change's
  `from.node`, as `postgres` through the exec path, in the scratch
  database `gm_reference` (dropped after, failure included): the target's
  schema dumped from `to.node`'s target database, the legacy tables
  copied into its schema `gm_legacy` (`COPY ... FROM PROGRAM`, a `psql`
  on the legacy database), then per mapped table, parents before children
  by the target's foreign keys, each legacy row inserted on its own (a
  subtransaction): a row whose expression or insert fails is rejected
  with its error's message, and its column named when the error names one
  or one expression alone fails. Then the figures: per table rows read,
  written and rejected, and a checksum per column the mapping's rows
  write, ordered by the table's `key` (default its primary key, else every
  checksummed column), the key as resolved written beside them (spec
  D809). Appended to `reference-<change id>.yaml` in the local
  implementation. `reference_run` is the same run on any `run(node, argv,
  stdin)`, so `gmctl check` (chunk 11) and the tests call it without the
  CLI; `expected_figures` gives `CHANGE_EXPECTED`, each table's `key`
  with it, so that `rows-match.sh` orders as the reference did.

The migration runs on the database's own session defaults; only the
checksums take `CHECKSUM_SETTINGS`. An added table's rows come from one
`SELECT` of its rows' `sql` (no `FROM`, the legacy tables visible through
the search path `gm_legacy, public`); a failing `SELECT` rejects the table
as one reject with an empty key.
"""

import hashlib
import json
import re
import shlex
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .model import GmError

MAPPING_DIR = "mapping"
SOURCE_RE = re.compile(r"^v([1-9][0-9]*)\.yaml$")
FIRST_HANDOUT = "player/mapping-v1.md"           # the bastion's seed file mapping-v1.md
FIRST_SEED = "mapping-v1.md"
SCHEDULED_HANDOUT = "player/scheduled/mapping-v{n}.md"

NONE = "—"
COLUMNS = ("Old field", "Old type", "New field", "New type", "Notes")
ROW_KEYS = ("old_field", "old_type", "new_field", "new_type", "notes")   # the players' columns
GM_ROW_KEYS = ("sql",)
SOURCE_KEYS = ("databases", "tables", "added_tables")
TABLE_KEYS = ("new_table", "key", "rows")
ADDED_TABLE_KEYS = ("key", "rows")
DIGEST_LINE = "<!-- mapping v{n} sha256:{hex} -->"
DIGEST_RE = re.compile(r"^<!-- mapping v([1-9][0-9]*) sha256:([0-9a-f]{64}) -->$")
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*(\.[A-Za-z_][A-Za-z0-9_$]*)?$")
QUALIFIED_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*\.[A-Za-z_][A-Za-z0-9_$]*$")
RENDER = "gmctl mapping render"

REFERENCE_DB = "gm_reference"
LEGACY_SCHEMA = "gm_legacy"
WORK_SCHEMA = "gm_ref"
REFERENCE_FILE = "reference-{change}.yaml"
REFERENCE_FORMAT = 1
REFERENCE_STAGES_FROM = "data-loaded"
RUN_AS = "postgres"
PHASES = ("setup", "check")
SCHEMA_MAPPING = "schema-mapping"

# §16.3: the one checksum text, shared with the standard rows-match.sh.
CHECKSUM_SQL = r"""SELECT md5(coalesce(string_agg(coalesce({column}::text, '\N'), E'\n'
                                ORDER BY {key}), ''))
FROM {table};"""
CHECKSUM_SETTINGS = (("TimeZone", "'UTC'"), ("DateStyle", "'ISO, YMD'"),
                     ("IntervalStyle", "'postgres'"), ("extra_float_digits", "1"),
                     ("bytea_output", "'hex'"))

PSQL = ("psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1")


# --- Sources ------------------------------------------------------------------------

def source_versions(sdir):
    """{n: path} of the scenario's well-named mapping sources."""
    folder = Path(sdir) / MAPPING_DIR
    found = {}
    if folder.is_dir():
        for path in folder.glob("*.yaml"):
            m = SOURCE_RE.match(path.name)
            if m:
                found[int(m.group(1))] = path
    return dict(sorted(found.items()))


def source_rel(n):
    return f"{MAPPING_DIR}/v{n}.yaml"


def handout_rel(n):
    """Where version n's handout is written (W3 §16.2)."""
    return FIRST_HANDOUT if n == 1 else SCHEDULED_HANDOUT.format(n=n)


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _rows(value):
    return value if isinstance(value, list) else []


def quote_ident(name):
    return '"' + str(name).replace('"', '""') + '"'


def quote_table(name):
    """`schema.table` (or `table`) as quoted SQL."""
    return ".".join(quote_ident(part) for part in str(name).split("."))


def quote_literal(text):
    return "'" + str(text).replace("'", "''") + "'"


def row_identity(row):
    """A row's identity in a revision: its new_field, else its old_field."""
    row = _mapping(row)
    return row.get("new_field") if row.get("new_field") is not None else row.get("old_field")


def check_source(data, rel, out):
    """The loader's check of one source's keys (W3 §16.1): `databases`
    {from, to}; `tables` per legacy table {new_table, key, rows}; the
    optional `added_tables`; each row the players' five columns and an
    optional `sql`."""
    if not isinstance(data, dict):
        out.append(f"{rel}: not a map (per legacy table, its new table and rows)")
        return
    for key in data:
        if key not in SOURCE_KEYS:
            out.append(f"{rel}: {key}: not a mapping source's key ({', '.join(SOURCE_KEYS)})")
    dbs = data.get("databases")
    if not isinstance(dbs, dict) or set(dbs) != {"from", "to"} \
            or not all(isinstance(dbs[k], str) and NAME_RE.match(dbs[k]) for k in dbs):
        out.append(f"{rel}: databases: missing or not {{from: <legacy database>, to: <target "
                   "database>}} (GM-only, the reference migration's, W3 §16.1)")
    tables = data.get("tables")
    if not isinstance(tables, dict):
        out.append(f"{rel}: tables: missing or not a map of legacy table -> its new table and "
                   "rows")
        tables = {}
    for name, table in tables.items():
        p = f"{rel}: tables.{name}"
        if not isinstance(name, str) or not TABLE_RE.match(name):
            out.append(f"{p}: not a table name ([schema.]table)")
        if not isinstance(table, dict):
            out.append(f"{p}: not a map ({', '.join(TABLE_KEYS)})")
            continue
        _check_keys(table, TABLE_KEYS, p, out)
        if "new_table" not in table:
            out.append(f"{p}.new_table: missing (<schema.table>, or null: dropped)")
        elif table["new_table"] is not None and not (
                isinstance(table["new_table"], str) and QUALIFIED_RE.match(table["new_table"])):
            out.append(f"{p}.new_table: not <schema.table> or null")
        _check_table_body(table, p, out, added=False)
    added = data.get("added_tables", {})
    if not isinstance(added, dict):
        out.append(f"{rel}: added_tables: not a map of <schema.table> -> its key and rows")
        added = {}
    for name, table in added.items():
        p = f"{rel}: added_tables.{name}"
        if not isinstance(name, str) or not QUALIFIED_RE.match(name):
            out.append(f"{p}: not <schema.table>")
        if not isinstance(table, dict):
            out.append(f"{p}: not a map ({', '.join(ADDED_TABLE_KEYS)})")
            continue
        _check_keys(table, ADDED_TABLE_KEYS, p, out)
        _check_table_body(table, p, out, added=True)


def _check_keys(table, allowed, p, out):
    for key in table:
        if key not in allowed:
            out.append(f"{p}: {key}: not a table's key ({', '.join(allowed)})")


def _check_table_body(table, p, out, added):
    key = table.get("key")
    if key is not None and not (isinstance(key, list) and key and all(
            isinstance(k, str) and NAME_RE.match(k) for k in key)):
        out.append(f"{p}.key: not a list of new columns (GM-only, the checksums' order)")
    rows = table.get("rows")
    if not isinstance(rows, list):
        out.append(f"{p}.rows: missing or not a list")
        return
    seen = set()
    for i, row in enumerate(rows):
        q = f"{p}.rows[{i}]"
        if not isinstance(row, dict):
            out.append(f"{q}: not a map ({', '.join(ROW_KEYS + GM_ROW_KEYS)})")
            continue
        for k in row:
            if k not in ROW_KEYS + GM_ROW_KEYS:
                out.append(f"{q}: {k}: not a row's key ({', '.join(ROW_KEYS + GM_ROW_KEYS)})")
        for k in ROW_KEYS:
            if k not in row:
                out.append(f"{q}.{k}: missing" + (" (null for none)" if k != "notes" else ""))
        for k in ("old_field", "new_field"):
            v = row.get(k)
            if v is not None and not (isinstance(v, str) and NAME_RE.match(v)):
                out.append(f"{q}.{k}: not a column name")
        for k in ("old_type", "new_type"):
            v = row.get(k)
            if v is not None and not (isinstance(v, str) and v.strip()):
                out.append(f"{q}.{k}: not a type (text, or null)")
        if not isinstance(row.get("notes"), str) and "notes" in row:
            out.append(f"{q}.notes: not text (\"\" for none)")
        if "sql" in row and not (isinstance(row["sql"], str) and row["sql"].strip()):
            out.append(f"{q}.sql: not an expression")
        if row.get("old_field") is None and row.get("new_field") is None:
            out.append(f"{q}: neither old_field nor new_field")
        if added and row.get("old_field") is not None:
            out.append(f"{q}.old_field: an added table's row has no old field")
        if added and row.get("new_field") is not None and not row.get("sql"):
            out.append(f"{q}.sql: missing (an added table's row is filled by its expression)")
        ident = row_identity(row)
        if ident is not None:
            if ident in seen:
                out.append(f"{q}: {ident}: a second row of that identity (its new_field, else "
                           "its old_field)")
            seen.add(ident)


def check_handouts(sdir, out):
    """The loader's staleness check (W3 §16.2): every source's handout
    exists and its last line is the digest of the source's bytes."""
    for n, path in source_versions(sdir).items():
        rel = handout_rel(n)
        handout = Path(sdir) / rel
        try:
            text = handout.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            out.append(f"{rel}: missing file (the handout of {source_rel(n)}; run {RENDER} "
                       "<scenario>)")
            continue
        lines = text.rstrip("\n").split("\n")
        m = DIGEST_RE.match(lines[-1]) if lines else None
        want = hashlib.sha256(path.read_bytes()).hexdigest()
        if m is None or int(m.group(1)) != n or m.group(2) != want:
            out.append(f"{rel}: stale: its digest line is not {source_rel(n)}'s (never edit "
                       f"the handout by hand; run {RENDER} <scenario>)")


def check_seed(sdir, nodes, out):
    """A scenario with mapping sources maps the first handout on each of
    its bastions, `mapping-v1.md: player/mapping-v1.md` (master spec 8.3,
    capture W3 §16.2, spec D806), as a panel maps `panel.md`."""
    if not source_versions(sdir):
        return
    bastions = [n for n in nodes if isinstance(n, dict) and n.get("role") == "bastion"]
    if not bastions:
        out.append(f"scenario.yaml: {MAPPING_DIR}/: no bastion node (the mapping's handout, "
                   f"{FIRST_SEED}, is on it)")
    for node in bastions:
        seeds = node.get("seed_files")
        if not isinstance(seeds, dict) or seeds.get(FIRST_SEED) != FIRST_HANDOUT:
            out.append(f"scenario.yaml: nodes[{node.get('name')}].seed_files.{FIRST_SEED}: a "
                       f"scenario with mapping sources maps {FIRST_SEED}: {FIRST_HANDOUT}, "
                       "the players' mapping (master spec 8.3)")


def check(sdir, nodes, out):
    """Every source's GM keys, every handout's digest and the bastions'
    seed line (the loader, after its own naming checks)."""
    for n, path in source_versions(sdir).items():
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue                    # the loader reported it
        if isinstance(data, dict):
            check_source(data, source_rel(n), out)
    check_handouts(sdir, out)
    check_seed(sdir, nodes, out)


# --- The handout --------------------------------------------------------------------

def _cell(value):
    if value is None:
        return NONE
    return " ".join(str(value).split()).replace("|", "\\|")


def _table_lines(rows):
    lines = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    for row in _rows(rows):
        row = _mapping(row)
        lines.append("| " + " | ".join(_cell(row.get(k)) for k in ROW_KEYS) + " |")
    return lines


def render_text(data, n, raw):
    """Version n's handout from its source `data` (loaded) and `raw` (its
    bytes, for the digest line): pure formatting."""
    data = _mapping(data)
    out = [f"# Mapping v{n}", ""]
    for legacy, table in _mapping(data.get("tables")).items():
        table = _mapping(table)
        new = table.get("new_table")
        out += [f"## {legacy} → {new if new is not None else '(dropped)'}", ""]
        out += _table_lines(table.get("rows")) + [""]
    for name, table in _mapping(data.get("added_tables")).items():
        out += [f"## (new) → {name}", ""]
        out += _table_lines(_mapping(table).get("rows")) + [""]
    out.append(DIGEST_LINE.format(n=n, hex=hashlib.sha256(raw).hexdigest()))
    return "\n".join(out) + "\n"


@dataclass
class RenderResult:
    written: list = field(default_factory=list)       # handouts' rel paths
    revisions: list = field(default_factory=list)     # (a, b, revision)

    def text(self):
        out = [f"wrote {rel}" for rel in self.written]
        for a, b, rev in self.revisions:
            out += revision_lines(rev, a, b)
        return "\n".join(out)


def load_sources(sdir):
    """{n: (data, raw)} of every source; GmError listing the problems of
    any that cannot be rendered."""
    problems, sources = [], {}
    versions = source_versions(sdir)
    folder = Path(sdir) / MAPPING_DIR
    if folder.is_dir():
        for path in sorted(folder.glob("*.yaml")):
            if not SOURCE_RE.match(path.name):
                problems.append(f"{MAPPING_DIR}/{path.name}: not a mapping source's name "
                                "(mapping/v<n>.yaml, n from 1)")
    if not versions:
        problems.append(f"{MAPPING_DIR}/v1.yaml: missing file (no mapping source)")
    for n in range(1, max(versions, default=0) + 1):
        if n not in versions:
            problems.append(f"{source_rel(n)}: missing file (the mapping's versions are "
                            "numbered from v1 without a gap)")
    for n, path in versions.items():
        raw = path.read_bytes()
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            problems.append(f"{source_rel(n)}: cannot be read: {' '.join(str(exc).split())}")
            continue
        check_source(data, source_rel(n), problems)
        sources[n] = (data, raw)
    if problems:
        raise GmError("the mapping sources cannot be rendered:\n  " + "\n  ".join(problems))
    return sources


def render(scenario_dir):
    """`gmctl mapping render`: every source's handout written, the
    revisions' summaries computed (each version against the one before)."""
    sdir = Path(scenario_dir)
    sources = load_sources(sdir)
    result = RenderResult()
    for n, (data, raw) in sources.items():
        rel = handout_rel(n)
        path = sdir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = render_text(data, n, raw)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
        result.written.append(rel)
        if n - 1 in sources:
            result.revisions.append((n - 1, n, revision(sources[n - 1][0], data)))
    return result


# --- The revision's summary ---------------------------------------------------------

def _all_tables(data):
    """{table label: table} of a source: legacy tables by name, added ones
    as `(new) <schema.table>`."""
    data = _mapping(data)
    tables = {name: _mapping(t) for name, t in _mapping(data.get("tables")).items()}
    for name, t in _mapping(data.get("added_tables")).items():
        tables[f"(new) {name}"] = _mapping(t)
    return tables


def _players_row(row):
    return {k: _mapping(row).get(k) for k in ROW_KEYS}


def revision(a, b):
    """What source `b` changes from source `a` (W3 §16.2): {"tables_added":
    [...], "tables_dropped": [...], "tables": {table: {"new_table": [old,
    new] (only when it changed), "added": [row], "removed": [row],
    "changed": [{"from": row, "to": row}]}}}, a table listed only when
    something in it changed; rows compared on the players' columns."""
    ta, tb = _all_tables(a), _all_tables(b)
    result = {"tables_added": [t for t in tb if t not in ta],
              "tables_dropped": [t for t in ta if t not in tb], "tables": {}}
    for name in tb:
        if name not in ta:
            continue
        old = {row_identity(r): _players_row(r) for r in _rows(ta[name].get("rows"))}
        new = {row_identity(r): _players_row(r) for r in _rows(tb[name].get("rows"))}
        entry = {}
        if ta[name].get("new_table") != tb[name].get("new_table"):
            entry["new_table"] = [ta[name].get("new_table"), tb[name].get("new_table")]
        added = [new[i] for i in new if i not in old]
        removed = [old[i] for i in old if i not in new]
        changed = [{"from": old[i], "to": new[i]} for i in new if i in old and old[i] != new[i]]
        if added or removed or changed or entry:
            entry.update(added=added, removed=removed, changed=changed)
            result["tables"][name] = entry
    return result


def _names(rows):
    return ", ".join(str(row_identity(r)) for r in rows) or NONE


def revision_lines(rev, a, b):
    out = [f"mapping v{a} -> v{b}: tables added: {', '.join(rev['tables_added']) or NONE}; "
           f"tables dropped: {', '.join(rev['tables_dropped']) or NONE}"]
    if not rev["tables"]:
        out.append("  no row added, removed or changed")
    for name, entry in rev["tables"].items():
        line = f"  {name}:"
        if "new_table" in entry:
            old, new = entry["new_table"]
            line += f" new table {old or '(dropped)'} -> {new or '(dropped)'};"
        changed = ", ".join(str(row_identity(c["to"])) for c in entry["changed"]) or NONE
        out.append(f"{line} rows added {_names(entry['added'])}; removed "
                   f"{_names(entry['removed'])}; changed {changed}")
    return out


# --- The checksum -------------------------------------------------------------------

def checksum_sql(column, table, key):
    """§16.3's query for one column of `table` (`schema.table`), ordered by
    the `key` columns."""
    return CHECKSUM_SQL.format(column=quote_ident(column), table=quote_table(table),
                               key=", ".join(quote_ident(k) for k in key))


def checksum_session():
    """The SET lines a checksum's session opens with (§16.3)."""
    return "".join(f"SET {name} = {value};\n" for name, value in CHECKSUM_SETTINGS)


# --- The reference migration --------------------------------------------------------

class ReferenceError(GmError):
    """The reference migration could not run."""


def _first_lines(text, n=3):
    lines = [line for line in (text or "").splitlines() if line.strip()]
    return " / ".join(lines[:n]) or "no output"


def _call(run, node, argv, stdin, what):
    rc, out, err = run(node, list(argv), stdin)
    if rc != 0:
        raise ReferenceError(f"reference migration: {what} on {node} failed (exit {rc}): "
                             f"{_first_lines(err) if err and err.strip() else _first_lines(out)}")
    return out or ""


def _json_line(out, what):
    lines = [line for line in out.splitlines() if line.strip()]
    if len(lines) != 1:
        raise ReferenceError(f"reference migration: {what}: expected one JSON line, got "
                             f"{len(lines)}")
    return json.loads(lines[0])


def _psql(db):
    return [*PSQL, "-d", db]


def _legacy_meta_sql(names):
    parts = []
    for name in names:
        rel = f"to_regclass({quote_literal(name)})"
        parts.append(
            f"jsonb_build_object({quote_literal(name)}, json_build_object("
            f"'found', {rel} IS NOT NULL, "
            "'cols', (SELECT json_agg(json_build_array(attname, format_type(atttypid, atttypmod))"
            f" ORDER BY attnum) FROM pg_attribute WHERE attrelid = {rel} AND attnum > 0 "
            "AND NOT attisdropped), "
            "'pk', (SELECT json_agg(a.attname ORDER BY array_position(i.indkey::int2[], "
            "a.attnum)) FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid AND "
            f"a.attnum = ANY (i.indkey::int2[]) WHERE i.indrelid = {rel} AND i.indisprimary)))")
    return "SELECT " + "\n || ".join(parts) + ";"


TARGET_META_SQL = """SELECT json_build_object(
 'tables', (SELECT json_object_agg(n.nspname || '.' || c.relname, json_build_object(
     'cols', (SELECT json_agg(json_build_array(attname, format_type(atttypid, atttypmod))
                     ORDER BY attnum) FROM pg_attribute
               WHERE attrelid = c.oid AND attnum > 0 AND NOT attisdropped),
     'pk', (SELECT json_agg(a.attname ORDER BY array_position(i.indkey::int2[], a.attnum))
              FROM pg_index i JOIN pg_attribute a
                ON a.attrelid = i.indrelid AND a.attnum = ANY (i.indkey::int2[])
             WHERE i.indrelid = c.oid AND i.indisprimary)))
     FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'p') AND n.nspname NOT IN ('pg_catalog', 'information_schema')),
 'fks', (SELECT json_agg(json_build_array(cn.nspname || '.' || cc.relname,
                                          pn.nspname || '.' || pc.relname))
     FROM pg_constraint k
     JOIN pg_class cc ON cc.oid = k.conrelid JOIN pg_namespace cn ON cn.oid = cc.relnamespace
     JOIN pg_class pc ON pc.oid = k.confrelid JOIN pg_namespace pn ON pn.oid = pc.relnamespace
    WHERE k.contype = 'f'));"""


@dataclass
class Plan:
    """One target table's part of the run."""
    legacy: str | None              # None: an added table
    target: str
    columns: list                   # [(new column, expression, its target type)]
    checksummed: list               # the new columns the mapping's rows write
    key: list                       # the checksums' order


def _plan(source, target_meta):
    """The tables to fill, parents first, with their columns, expressions
    and keys; ReferenceError when the target lacks a table or column."""
    tmeta = _mapping(target_meta.get("tables"))
    plans = []
    entries = [(legacy, t.get("new_table"), t) for legacy, t in
               _mapping(source.get("tables")).items() if t.get("new_table")]
    entries += [(None, name, t) for name, t in _mapping(source.get("added_tables")).items()]
    for legacy, target, table in entries:
        meta = tmeta.get(target)
        if meta is None:
            raise ReferenceError(f"reference migration: {target}: no such table in the target's "
                                 "schema")
        types = {c: t for c, t in meta.get("cols") or []}
        columns, checksummed = [], []
        for row in _rows(table.get("rows")):
            new = row.get("new_field")
            if new is None:
                continue
            if new not in types:
                raise ReferenceError(f"reference migration: {target}.{new}: no such column in "
                                     "the target's schema")
            checksummed.append(new)
            sql = row.get("sql")
            if sql is None and row.get("old_field") is not None:
                sql = f"{quote_ident(row['old_field'])}::{row.get('new_type') or types[new]}"
            if sql is not None:
                columns.append((new, sql, types[new]))
        key = table.get("key") or meta.get("pk") or checksummed
        plans.append(Plan(legacy, target, columns, checksummed, list(key)))
    return _parents_first(plans, target_meta.get("fks") or [])


def _parents_first(plans, fks):
    """`plans` reordered so that a table's referenced tables come first,
    the source's order kept otherwise (a cycle keeps it too)."""
    targets = {p.target for p in plans}
    parents = {p.target: {parent for child, parent in fks
                          if child == p.target and parent in targets and parent != p.target}
               for p in plans}
    done, ordered, pending = set(), [], list(plans)
    while pending:
        ready = next((p for p in pending if parents[p.target] <= done), pending[0])
        pending.remove(ready)
        ordered.append(ready)
        done.add(ready.target)
    return ordered


def _copy_program(legacy_db, legacy, cols):
    select = f"COPY (SELECT {', '.join(quote_ident(c) for c, _ in cols)} FROM {legacy}) TO STDOUT"
    return " ".join(shlex.quote(a) for a in ("psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d",
                                             legacy_db, "-c", select))


def _legacy_table(legacy):
    return f"{LEGACY_SCHEMA}.{quote_ident(legacy)}"


def _probe(plan, src):
    """PL/pgSQL finding the first expression that fails alone."""
    out = []
    for new, sql, ctype in plan.columns:
        out.append(f"""        IF v_col IS NULL THEN
          BEGIN
            PERFORM CAST(({sql}) AS {ctype}) {src};
          EXCEPTION WHEN OTHERS THEN v_col := {quote_literal(new)};
          END;
        END IF;""")
    return "\n".join(out)


def _table_block(plan, legacy_meta):
    target = quote_table(plan.target)
    cols = ", ".join(quote_ident(c) for c, _, _ in plan.columns)
    exprs = ", ".join(f"({sql})" for _, sql, _ in plan.columns)
    label = quote_literal(plan.legacy if plan.legacy is not None else "")
    tlabel = quote_literal(plan.target)
    if plan.legacy is None:
        select = ", ".join(f"({sql}) AS c{i}" for i, (_, sql, _) in enumerate(plan.columns))
        values = ", ".join(f"r.c{i}" for i in range(len(plan.columns)))
        return f"""DO $gm$
DECLARE r record; n_read bigint := 0; n_written bigint := 0;
        v_col text; v_msg text;
BEGIN
  PERFORM set_config('search_path', '{LEGACY_SCHEMA}, public', true);
  BEGIN
    FOR r IN SELECT {select} LOOP
      n_read := n_read + 1;
      BEGIN
        INSERT INTO {target} ({cols}) VALUES ({values});
        n_written := n_written + 1;
      EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT, v_col = COLUMN_NAME;
        INSERT INTO {WORK_SCHEMA}.rejects VALUES ({label}, {tlabel}, '{{}}'::jsonb,
                                             nullif(v_col, ''), v_msg);
      END;
    END LOOP;
  EXCEPTION WHEN OTHERS THEN
    GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT;
    INSERT INTO {WORK_SCHEMA}.rejects VALUES ({label}, {tlabel}, '{{}}'::jsonb, NULL, v_msg);
  END;
  INSERT INTO {WORK_SCHEMA}.counts VALUES ({label}, {tlabel}, n_read, n_written);
END
$gm$;
"""
    meta = legacy_meta[plan.legacy]
    pk = meta.get("pk") or []
    key = ("jsonb_build_object(" + ", ".join(f"{quote_literal(k)}, l.{quote_ident(k)}"
                                             for k in pk) + ")") if pk else "to_jsonb(l)"
    order = ", ".join(f"l.{quote_ident(k)}" for k in pk) if pk else "l.ctid"
    src = f"FROM {_legacy_table(plan.legacy)} AS l WHERE l.ctid = r.gm_ctid"
    insert = (f"INSERT INTO {target} ({cols}) SELECT {exprs} {src};" if plan.columns
              else f"INSERT INTO {target} DEFAULT VALUES;")
    return f"""DO $gm$
DECLARE r record; n_read bigint := 0; n_written bigint := 0;
        v_col text; v_msg text;
BEGIN
  FOR r IN SELECT l.ctid AS gm_ctid, {key} AS gm_key
             FROM {_legacy_table(plan.legacy)} AS l ORDER BY {order} LOOP
    n_read := n_read + 1;
    BEGIN
      {insert}
      n_written := n_written + 1;
    EXCEPTION WHEN OTHERS THEN
      GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT, v_col = COLUMN_NAME;
      v_col := nullif(v_col, '');
{_probe(plan, src)}
      INSERT INTO {WORK_SCHEMA}.rejects VALUES ({label}, {tlabel}, r.gm_key, v_col, v_msg);
    END;
  END LOOP;
  INSERT INTO {WORK_SCHEMA}.counts VALUES ({label}, {tlabel}, n_read, n_written);
END
$gm$;
"""


def migration_script(plans, legacy_db, legacy_meta):
    """The SQL run in gm_reference: the legacy tables copied, every table
    filled row by row, the counts and rejects returned as one JSON line."""
    out = [f"CREATE SCHEMA {LEGACY_SCHEMA};", f"CREATE SCHEMA {WORK_SCHEMA};",
           f"CREATE TABLE {WORK_SCHEMA}.rejects (legacy text, target text, key jsonb, "
           "col text, reason text, n bigserial);",
           f"CREATE TABLE {WORK_SCHEMA}.counts (legacy text, target text, n_read bigint, "
           "n_written bigint);"]
    for legacy, meta in legacy_meta.items():
        cols = meta["cols"]
        out.append(f"CREATE TABLE {_legacy_table(legacy)} ("
                   + ", ".join(f"{quote_ident(c)} {t}" for c, t in cols) + ");")
        out.append(f"COPY {_legacy_table(legacy)} FROM PROGRAM "
                   f"{quote_literal(_copy_program(legacy_db, legacy, cols))};")
        out.append(f"ANALYZE {_legacy_table(legacy)};")
    out += [_table_block(plan, legacy_meta) for plan in plans]
    out.append(f"""SELECT json_build_object(
 'counts', (SELECT json_agg(json_build_array(target, n_read, n_written)) FROM {WORK_SCHEMA}.counts),
 'rejects', (SELECT json_agg(json_build_array(target, key, col, reason) ORDER BY n)
               FROM {WORK_SCHEMA}.rejects));""")
    return "\n".join(out) + "\n"


def checksum_script(plans):
    out = [checksum_session()]
    for plan in plans:
        for column in plan.checksummed:
            out.append(checksum_sql(column, plan.target, plan.key))
    return "\n".join(out) + "\n"


def reference_run(run, source, from_node, to_node, phase="setup", now=None):
    """One reference migration of `source` (a loaded mapping source), its
    run as §16.4's file lists it. `run(node, argv, stdin)` runs argv as
    postgres on the node and returns (returncode, stdout, stderr).
    gm_reference is dropped after, failure included; ReferenceError when
    the run fails."""
    if phase not in PHASES:
        raise GmError(f"reference migration: phase {phase!r}: not {' or '.join(PHASES)}")
    dbs = _mapping(source.get("databases"))
    legacy_db, target_db = dbs.get("from"), dbs.get("to")
    if not legacy_db or not target_db:
        raise ReferenceError("reference migration: the mapping source names no databases "
                             "{from, to}")
    started = time.monotonic()
    at = now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    ddl = _call(run, to_node, ["pg_dump", "-s", "--no-owner", "--no-privileges", "-d", target_db],
                "", f"the target's schema ({target_db})")
    drop = f"DROP DATABASE IF EXISTS {REFERENCE_DB} WITH (FORCE);"
    _call(run, from_node, _psql("postgres"), drop + f"\nCREATE DATABASE {REFERENCE_DB};\n",
          f"creating {REFERENCE_DB}")
    failure = None
    try:
        _call(run, from_node, _psql(REFERENCE_DB), ddl, "loading the target's schema")
        target_meta = _json_line(_call(run, from_node, _psql(REFERENCE_DB), TARGET_META_SQL,
                                       "reading the target's tables"), "the target's tables")
        plans = _plan(source, target_meta)
        legacy_names = [p.legacy for p in plans if p.legacy is not None]
        legacy_meta = {}
        if legacy_names:
            legacy_meta = _json_line(_call(run, from_node, _psql(legacy_db),
                                           _legacy_meta_sql(legacy_names),
                                           f"reading the legacy tables ({legacy_db})"),
                                     "the legacy tables")
            missing = [n for n, m in legacy_meta.items() if not m.get("found")]
            if missing:
                raise ReferenceError(f"reference migration: legacy table(s) "
                                     f"{', '.join(missing)} not in database {legacy_db}")
        result = _json_line(_call(run, from_node, _psql(REFERENCE_DB),
                                  migration_script(plans, legacy_db, legacy_meta),
                                  "the migration"), "the migration's figures")
        sums = [line for line in _call(run, from_node, _psql(REFERENCE_DB),
                                       checksum_script(plans), "the checksums").splitlines()
                if line.strip()]
    except Exception as exc:            # re-raised below, once gm_reference is dropped
        failure = exc
    try:
        _call(run, from_node, _psql("postgres"), drop, f"dropping {REFERENCE_DB}")
    except GmError as exc:
        if failure is None:
            raise
        raise ReferenceError(f"{failure}; dropping {REFERENCE_DB} failed too: {exc}") \
            from failure
    if failure is not None:
        raise failure
    expected = sum(len(p.checksummed) for p in plans)
    if len(sums) != expected:
        raise ReferenceError(f"reference migration: {len(sums)} checksum(s) for {expected} "
                             "column(s)")
    counts = {t: (r, w) for t, r, w in result.get("counts") or []}
    rejects = {}
    for target, key, col, reason in result.get("rejects") or []:
        rejects.setdefault(target, []).append({"key": key, "column": col, "reason": reason})
    tables, it = [], iter(sums)
    for plan in plans:
        read, written = counts.get(plan.target, (0, 0))
        tables.append({"legacy": plan.legacy, "target": plan.target, "key": list(plan.key),
                       "read": read,
                       "written": written, "rejected": len(rejects.get(plan.target, [])),
                       "checksums": {c: next(it) for c in plan.checksummed},
                       "rejects": rejects.get(plan.target, [])})
    return {"phase": phase, "at": at, "seconds": round(time.monotonic() - started, 3),
            "tables": tables}


def last_source(sdir):
    """(n, loaded data) of the scenario's last mapping source."""
    versions = source_versions(sdir)
    if not versions:
        raise GmError(f"no mapping source in {Path(sdir) / MAPPING_DIR}")
    n = max(versions)
    return n, yaml.safe_load(versions[n].read_text(encoding="utf-8"))


def reference_path(ldir, change_id):
    return Path(ldir) / REFERENCE_FILE.format(change=change_id)


def append_run(ldir, change_id, n, run):
    """The run appended to reference-<change id>.yaml (oldest first)."""
    from . import localimpl
    path = reference_path(ldir, change_id)
    doc = localimpl.read_yaml(path) if path.exists() else None
    runs = list(_rows(_mapping(doc).get("runs")))
    runs.append(run)
    localimpl.write_yaml(path, {"format": REFERENCE_FORMAT, "change": change_id,
                                "mapping": f"v{n}", "runs": runs},
                         "# The reference migration's runs (v1.2 capture W3 §16.4).\n"
                         "# Written by gmctl; never edit by hand (capture W2-A).\n")


def expected_figures(ldir, change_id):
    """CHANGE_EXPECTED's value (W3 §15.2) from the file's last run, or None
    when the change has no run yet. Each table carries the run's `key`
    (spec D809); a run written before it had none, and its tables go
    without one (`rows-match.sh` then falls back to the primary key)."""
    from . import localimpl
    path = reference_path(ldir, change_id)
    runs = _rows(_mapping(localimpl.read_yaml(path) if path.exists() else None).get("runs"))
    if not runs:
        return None
    tables = []
    for t in runs[-1]["tables"]:
        entry = {"target": t["target"], "rows": t["written"]}
        if t.get("key"):
            entry["key"] = list(t["key"])
        entry["checksums"] = t["checksums"]
        tables.append(entry)
    return {"tables": tables}


def mapping_changes(answer_key, only=None):
    """The answer key's schema-mapping changes, those named in `only` when
    given; GmError naming an unknown or non-mapping id."""
    changes = [c for c in _rows(_mapping(answer_key).get("changes"))
               if isinstance(c, dict) and c.get("kind") == SCHEMA_MAPPING]
    if only:
        ids = {c.get("id") for c in changes}
        for cid in only:
            if cid not in ids:
                raise GmError(f"--change {cid}: not a schema-mapping change of the answer key "
                              f"({', '.join(map(str, ids)) or 'none'})")
        changes = [c for c in changes if c.get("id") in only]
    if not changes:
        raise GmError("the answer key has no schema-mapping change")
    return changes


@dataclass
class ReferenceResult:
    game_id: str
    runs: list = field(default_factory=list)        # (change id, mapping n, run)

    def text(self):
        out = []
        for cid, n, run in self.runs:
            out.append(f"{cid} (mapping v{n}, {run['phase']}): {run['seconds']} s")
            for t in run["tables"]:
                out.append(f"  {t['legacy'] or '(new)'} -> {t['target']}: read {t['read']}, "
                           f"written {t['written']}, rejected {t['rejected']}")
        return "\n".join(out)


def reference(scenario_dir, playground, changes=None, phase="setup", docker=None, now=None):
    """`gmctl mapping reference`: each schema-mapping change's reference
    migration (those in `changes` when given) on its from.node, appended to
    its reference-<id>.yaml; also `gmctl check`'s rerun (phase "check")."""
    from . import localimpl, state
    from .docker import for_local_dir
    from .execnode import exec_node
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    allowed = state.DEPLOYED_STAGES[state.DEPLOYED_STAGES.index(REFERENCE_STAGES_FROM):]
    if st.get("stage") not in allowed:
        raise GmError(f"game {st.get('game_id')} is at stage {st.get('stage')}; the reference "
                      f"migration needs the data loaded (stage {' or '.join(allowed)})")
    impl = localimpl.read_implementation(ldir)
    scenario = localimpl.load_game_scenario(scenario_dir, ldir)
    docker = docker or for_local_dir(ldir)

    def run(node, argv, stdin):
        res = exec_node(ldir, node, RUN_AS, stdin=stdin, argv=argv, docker=docker, impl=impl)
        return res.returncode, res.stdout, res.stderr

    n, source = last_source(scenario_dir)
    result = ReferenceResult(impl.get("game_id"))
    for change in mapping_changes(scenario.answer_key, changes):
        one = reference_run(run, source, change["from"]["node"], change["to"]["node"],
                            phase=phase, now=now)
        append_run(ldir, change["id"], n, one)
        result.runs.append((change["id"], n, one))
    return result
