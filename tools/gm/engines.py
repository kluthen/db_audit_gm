"""A brick's engines, the images of a node's pin and their checks (v1.4.1 capture
W1 §2.1). A `Definition` is received, never built or imported: the loader is
above this module."""

import datetime
import re
from pathlib import Path

from tools.gm.base import GmError, _dict, _inside, _item_label, _path_problem, _rel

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
