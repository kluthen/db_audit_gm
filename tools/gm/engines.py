"""A brick's engines, the images of a node's pin and their checks (v1.4.1 capture
W1 §2.1). A `Definition` is received, never built or imported: the loader is
above this module."""

import datetime
import json
import os
import re
import shlex
from dataclasses import dataclass
from pathlib import Path

import yaml

from tools.gm.base import GmError, _dict, _inside, _item_label, _path_problem, _rel

# --- Engines (v1.2 master spec 5.2 to 5.4; capture W1 §1) ------------------

ENGINE_STATUSES = ("current", "supported", "legacy", "retired")
ENGINE_ID_RE = re.compile(r"^\d+(\.\d+)*$")
ENGINE_COMPARISON_RE = re.compile(r"^\s*(>=|<=|==|>|<)\s*(\d+(?:\.\d+)*)\s*$")
ENGINE_BUILD_ARG_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
ENGINE_RESERVED_BUILD_ARGS = ("ENGINE", "ENGINE_SOURCE")   # the build's own (capture W1 §2.2)
# What a test evaluates or sets: `gmctl engine show`'s names, the test kit's, the shell's
# (v1.4.1 capture W1 §3.5, D956). An argument so named would replace the real value.
TEST_NAMES = ("RELEASE", "STATUS", "UPSTREAM_EOL", "PROVEN", "IMAGE", "SOURCE", "MANAGED",
              "SETTINGS_REMOVED_AFTER", "PATH")
TEST_NAME_PREFIXES = ("KNOB_", "READS_", "KIT_", "GMTEST_")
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
    set (capture W1 §1.2, §1.3); on a brick with versions as files, each
    one's exact release too, release and pair_release (v1.4.1 capture W1
    §3.7)."""
    engines = brick_engines(definition.data)
    with_files = ENGINE_FILES_KEY in _dict(definition.data)
    pin = {"id": definition.id, "version": definition.version, "engine": definition.engine}
    if with_files:
        pin["release"] = _dict(engines.get(definition.engine)).get("minor")
    if definition.pair is not None:
        pin["pair"] = definition.pair
        if with_files:
            pin["pair_release"] = _dict(engines.get(definition.pair)).get("minor")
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


# --- A version's file, a pair's, the recipe (v1.4.1 capture W1 §3.1 to §3.5) --

ENGINE_FOLDER = "engines"           # bricks/<brick>/engines/<engine>.yaml, <from>-<to>.yaml
ENGINE_FILES_KEY = "engine_files"   # the joined data's mark of a brick with files: {pairs: [...]}
VERSION_KEYS = ("engine", "minor", "status", "upstream_eol", "source", "image_suffix", "proven",
                "reads", "built", "knobs", "settings_removed_after", "managed", "notes",
                "build")            # in the order they are written
VERSION_REQUIRED = VERSION_KEYS[:6]
PAIR_KEYS = ("from", "to", "proven")
PROVEN_KEYS = ("by", "brick", "date", "passed", "not_applicable")
PROVEN_BY = ("addition", "release")
# proof()'s states
ABSENT, ADDITION, STALE, RELEASE = "absent", "addition", "stale", "release"
NO_RECIPE_FORMS = ("none", "not_yet")   # additions: {<form>: <reason>} in place of a recipe
WRITTEN_BY = "# Written by gmctl engine.\n"


@dataclass
class _EngineFile:
    """A file of a brick's engines/ folder, as read."""
    path: Path
    ids: tuple                      # (engine,), (from, to), or () when the name is neither
    data: dict = None
    problem: str = None             # why there is no data


def _read_engine_files(brick_dir):
    """The brick's `engines/*.yaml` by name, each an _EngineFile; never raises
    on one that cannot be read."""
    files = []
    for path in sorted((Path(brick_dir) / ENGINE_FOLDER).glob("*.yaml")):
        ids = tuple(path.stem.split("-"))
        found = _EngineFile(path, ids if len(ids) <= 2 and all(map(ENGINE_ID_RE.match, ids))
                            else ())
        try:
            found.data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, yaml.YAMLError) as exc:    # ValueError: not UTF-8, no such day
            found.problem = f"cannot be read: {' '.join(str(exc).split())}"
        else:
            if not isinstance(found.data, dict):
                found.data, found.problem = None, "not a mapping"
        files.append(found)
    return files


def _pair_ids(record):
    """A pair record's two engine ids, `(from, to)`."""
    return tuple(engine_id(_dict(_dict(record).get(end)).get("engine")) for end in ("from", "to"))


def join_engine_files(data, brick_dir):
    """`brick.yaml`'s data with the versions of `engines/` in `engines:`, as if
    written there: the current one first, then the newest first, each with
    its `built` filled in and its `pair_with` from the pairs' files; the
    data itself without a folder, or when it lists its engines itself. A
    file that cannot be read, or whose name is not its engine's, is left
    out: _check_brick_engines reports it (capture W1 §3.4)."""
    files = _read_engine_files(brick_dir)
    if not files or "engines" in data:
        return data
    entries = [dict(f.data) for f in files if f.data is not None
               and f.ids == (engine_id(f.data.get("engine")),)]
    pairs = [f.data for f in files if f.data is not None and f.ids == _pair_ids(f.data)]
    pairs.sort(key=lambda r: [engine_key(e) for e in _pair_ids(r)], reverse=True)
    entries.sort(key=lambda e: engine_key(engine_id(e["engine"])), reverse=True)
    entries.sort(key=lambda e: e.get("status") != "current")
    for entry in entries:
        entry.setdefault("built", entry.get("status") == "current")
        entry["pair_with"] = [to for from_, to in map(_pair_ids, pairs)
                              if from_ == engine_id(entry["engine"])]
    return {**data, "engines": entries, ENGINE_FILES_KEY: {"pairs": pairs}}


def _form_problems(data, brick_dir, base):
    """What makes a brick's versions ambiguous: both forms, the loader's own
    key in brick.yaml, a `*.yml` beside the files."""
    label = _rel(Path(brick_dir) / "brick.yaml", base)
    out = []
    files = _read_engine_files(brick_dir)
    if files and "engines" in data:
        names = [f for f in files if len(f.ids) == 1] or files
        out.append(f"{label}: engines: this brick's versions are files "
                   f"({', '.join(f'{ENGINE_FOLDER}/{f.path.name}' for f in names)}): one form or "
                   "the other (v1.4.1 master spec 4.1)")
    if ENGINE_FILES_KEY in data:
        out.append(f"{label}: {ENGINE_FILES_KEY}: the loader's own key, never written")
    for path in sorted((Path(brick_dir) / ENGINE_FOLDER).glob("*.yml")):
        out.append(f"{_rel(path, base)}: a version's file ends in .yaml")
    return out


def load_brick(brick_dir):
    """A brick's data, its versions' files joined; GmError when a file cannot
    be read. For who needs the versions without the loader's checks."""
    brick_dir = Path(brick_dir)
    base = brick_dir.parent.parent
    path = brick_dir / "brick.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise GmError(f"{_rel(path, base)}: cannot be read: {' '.join(str(exc).split())}") \
            from None
    if not isinstance(data, dict):
        raise GmError(f"{_rel(path, base)}: not a mapping")
    problems = _form_problems(data, brick_dir, base) + [
        f"{_rel(f.path, base)}: {f.problem}" for f in _read_engine_files(brick_dir) if f.problem]
    if problems:
        raise GmError("; ".join(problems))
    return join_engine_files(data, brick_dir)


def brick_ids(catalog_root, brick_id=None):
    """The ids of the catalog's bricks; `brick_id` alone when given, GmError
    naming those there are when it is none of them."""
    folder = Path(catalog_root) / "bricks"
    names = [p.name for p in sorted(folder.iterdir()) if (p / "brick.yaml").is_file()]
    if brick_id is not None and brick_id not in names:
        raise GmError(f"no brick {brick_id} ({', '.join(names)})")
    return names if brick_id is None else [brick_id]


def load_bricks(catalog_root, brick_id=None):
    """The catalog's bricks by id, each as load_brick gives it; one alone with
    `brick_id`, GmError when there is none of that name."""
    folder = Path(catalog_root) / "bricks"
    return [load_brick(folder / name) for name in brick_ids(catalog_root, brick_id)]


def proof(brick_data, record):
    """What proves a version or a pair, `record` its entry or its file's data
    (capture W1 §3.2): absent; addition, by its brick's test on this brick
    version; stale, on another; release, by a release of the game, as every
    entry of brick.yaml's own list."""
    if ENGINE_FILES_KEY not in brick_data:
        return RELEASE
    proven = _dict(_dict(record).get("proven"))
    if proven.get("by") == "release":
        return RELEASE
    if proven.get("by") != "addition":
        return ABSENT
    return ADDITION if str(proven.get("brick")) == str(brick_data.get("version")) else STALE


def pair_record(brick_data, engine, pair):
    """The pair's file as read, or None."""
    for record in _dict(_dict(brick_data).get(ENGINE_FILES_KEY)).get("pairs") or []:
        if _pair_ids(record) == (engine, pair):
            return record
    return None


def pair_moved(brick_data, record):
    """Whether a pair's file names a release that is no longer the one of its
    version's file: it holds only at both (capture W1 §3.3)."""
    engines = brick_engines(brick_data)
    return any(_dict(record[end]).get("release") != _dict(engines.get(eid)).get("minor")
               for end, eid in zip(("from", "to"), _pair_ids(record)))


def recipe(brick_data):
    """The brick's recipe (`additions:`), or None."""
    block = _dict(_dict(brick_data).get("additions"))
    return block if block and not set(block) & set(NO_RECIPE_FORMS) else None


def no_recipe(brick_data):
    """`(form, reason)` of a brick that says why it has no recipe, or None."""
    block = _dict(_dict(brick_data).get("additions"))
    return next(((form, block[form]) for form in NO_RECIPE_FORMS if form in block), None)


def recipe_reads(steps, engine):
    """What the recipe `steps` says a version reads (capture W2 §1.3): product
    to a range, of a list the first entry whose `engines` holds the version;
    {} when it says nothing of it."""
    out = {}
    for product, spec in _dict(steps.get("reads")).items():
        if _is_reads_list(spec):
            spec = next((entry["range"] for entry in spec
                         if engine_in_range(engine, entry.get("engines"))), None)
        if spec is not None:
            out[product] = spec
    return out


def _is_reads_list(spec):
    """Whether a recipe's `reads` gives a list of {engines, range}, not one
    range, which may be a list of versions."""
    return isinstance(spec, list) and bool(spec) and all(isinstance(e, dict) for e in spec)


def range_text(spec):
    """An engine range as text."""
    return ", ".join(map(str, spec)) if isinstance(spec, list) else str(spec)


def engine_file(brick_dir, name):
    """The path of a version's file, `name` its engine (15), or of a pair's
    (15-17)."""
    return Path(brick_dir) / ENGINE_FOLDER / f"{name}.yaml"


def restore_engine_file(brick_dir, name, content):
    """Put back a version's or a pair's file as it was: `content`, the bytes
    read before a write."""
    path = engine_file(brick_dir, name)
    path.parent.mkdir(exist_ok=True)
    draft = path.with_name(f".{path.name}.tmp")      # never read: not *.yaml
    try:
        draft.write_bytes(content)
        os.replace(draft, path)
    finally:
        draft.unlink(missing_ok=True)
    return path


def remove_engine_file(brick_dir, name):
    """Remove a version's or a pair's file, when there is one."""
    engine_file(brick_dir, name).unlink(missing_ok=True)


def _write_engine_file(brick_dir, name, data):
    text = WRITTEN_BY + yaml.safe_dump(data, sort_keys=False, allow_unicode=True,
                                       default_flow_style=False)
    return restore_engine_file(brick_dir, name, text.encode("utf-8"))


def _ordered(data, keys):
    return {key: data[key] for key in keys if key in data}


def write_version_file(brick_dir, entry):
    """Write a version's file from its entry, as read or as joined (what the
    join fills in is left out), and return its path; GmError, nothing
    written, when the file breaks its own table (capture W1 §3.4). It checks
    that one file, not the brick, its recipe nor its other versions: read
    the brick again after it, and put the file back on a missing item."""
    brick_dir, entry = Path(brick_dir), dict(entry)
    entry.pop("pair_with", None)
    if entry.get("built") is (entry.get("status") == "current"):
        entry.pop("built")
    name = str(entry.get("engine"))
    out = []
    _check_version_file(entry, name, f"{ENGINE_FOLDER}/{name}.yaml", brick_dir, brick_dir, None,
                        set(), out)
    if out:
        raise GmError("; ".join(out))
    if "proven" in entry:
        entry["proven"] = _ordered(entry["proven"], PROVEN_KEYS)
    return _write_engine_file(brick_dir, name, _ordered(entry, VERSION_KEYS))


def write_pair_file(brick_dir, record):
    """Write a pair's file and return its path; GmError, nothing written, when
    the file breaks its own table. As write_version_file, it does not check
    the brick: read it again."""
    name = "-".join(map(str, _pair_ids(record)))
    have = {f.ids[0] for f in _read_engine_files(brick_dir) if len(f.ids) == 1}
    out = []
    _check_pair_file(record, name, f"{ENGINE_FOLDER}/{name}.yaml", have, out)
    if out:
        raise GmError("; ".join(out))
    record = _ordered(record, PAIR_KEYS)
    if "proven" in record:
        record["proven"] = _ordered(record["proven"], PROVEN_KEYS)
    return _write_engine_file(brick_dir, name, record)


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
    engine is `<repository>:<version>-<image_suffix>`; a pair adds its
    second engine's suffix from its first digit (`pg15.20-17.12`: a
    replaced release never shares a tag), or that engine's id when the
    suffix holds none (v1.4.1 capture W1 §3.3)."""
    image = str(definition.data["image"])
    if _current_pin(definition):
        return image
    key = f"{image_repository(image)}:{definition.version}-{_image_suffix(definition)}"
    if definition.pair is None:
        return key
    pair_entry = _dict(brick_engines(definition.data).get(definition.pair))
    digits = re.search(r"\d.*", str(pair_entry.get("image_suffix") or ""))
    return f"{key}-{digits.group() if digits else definition.pair}"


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


# --- The pin and its refusals (v1.4.1 capture W1 §3.6) -----------------------

def _check_engine_pin(ref, brick, p, out):
    """A node's `engine`, `release`, `pair` and `pair_release` (v1.2 master
    spec 5.3; v1.4.1 capture W1 §3.6): each version one of the brick's, never
    retired, proven, and at the release named; the default engine filled in;
    the pair one the brick has an image for. Sets the Definition's engine
    and pair and resolves the volumes' {engine} token (capture W1 §2.3)."""
    at = f"scenario.yaml: {p}.brick"
    engines = brick_engines(brick.data)
    refusal = _version_refusal(ref, "engine", "release", brick)
    eid = engine_id(ref.get("engine"))
    if refusal is not None:
        out.append(f"{at}{refusal}")
    if eid in engines and engines[eid].get("status") != "retired":
        brick.engine = eid
    if "pair" in ref:
        if not engines:
            pair_refusal = (f".pair: brick {brick.id} {brick.version} declares no engines: no "
                            "pair image")
        else:
            pair_refusal = _version_refusal(ref, "pair", "pair_release", brick)
        if pair_refusal is None and refusal is None:
            pair_refusal = _pair_refusal(brick, engine_id(ref["pair"]))
        if pair_refusal is not None:
            out.append(f"{at}{pair_refusal}")
        elif refusal is None:
            brick.pair = engine_id(ref["pair"])
    elif "pair_release" in ref:
        out.append(f"{at}.pair_release: {ref['pair_release']}, but the pin names no pair")
    # On a pair node, a volume's pair_path replaces its path (capture W3 §14.2).
    for volume in brick.data.get("volumes") or [] \
            if isinstance(brick.data.get("volumes"), list) else []:
        if not isinstance(volume, dict):
            continue
        if brick.pair is not None and isinstance(volume.get("pair_path"), str):
            volume["path"] = volume["pair_path"]
        if isinstance(volume.get("path"), str) and brick.engine is not None:
            volume["path"] = volume["path"].replace(ENGINE_TOKEN, brick.engine)


def _version_refusal(ref, key, release_key, brick):
    """The first reason to refuse one version of a pin, the text after
    `.brick`, or None: `key` engine or pair, `release_key` its release's."""
    engines = brick_engines(brick.data)
    shown = f"brick {brick.id} {brick.version}"
    eid = engine_id(ref[key]) if key in ref else brick.engine
    if eid is None and key in ref:
        return f".{key}: {ref[key]!r} is not an engine id (a dotted number, \"13\")"
    release = ref.get(release_key)
    if release_key in ref and not (isinstance(release, str) and ENGINE_ID_RE.match(release)):
        return f".{release_key}: {release!r} is not a quoted release (\"15.20\")"
    if eid not in (engines or (brick.engine,)):
        # A default the brick lacks is the brick's missing item, reported there.
        return f".{key}: {_unknown_version(brick, eid, release)}" if key in ref else None
    if not engines:
        return None if release is None else (
            f".{release_key}: {release}, but {shown} declares no engines: its version is its "
            "release")
    entry = engines[eid]
    if entry.get("status") == "retired":
        return f".{key}: {eid} is retired in {shown}: refused in a new scenario (master spec 5.2)"
    state, minor = proof(brick.data, entry), entry.get("minor")
    add = f"gmctl engine add {brick.id} {eid}"
    if state == ABSENT:
        return (f".{key}: {eid} is not proven on {shown}: it is being added, or its test failed; "
                f"{add}")
    if release is not None and release != minor:
        found = f".{release_key}: {release}, but {shown} has {minor}"
        if state == RELEASE:
            return (f"{found}, proven by a release of the game: review the scenario for {minor}, "
                    "then name it")
        return (f"{found}; {add} --release {release} replaces it once its test passes"
                f"{publisher_limit(brick.data, release)}")
    if state == STALE:
        return (f".{key}: {eid} was proven on brick {brick.id} {entry['proven'].get('brick')}, "
                f"and the brick is now {brick.version}; gmctl engine test {brick.id} {eid}")
    if state == ADDITION and release is None:
        return (f".{release_key}: missing: engine {eid} is proven by addition only, so the "
                f"scenario names its exact release (\"{minor}\" here)")
    return None


def _unknown_version(brick, eid, release):
    """Why a version the brick lacks is refused, and the way out."""
    engines = brick_engines(brick.data)
    shown = f"brick {brick.id} {brick.version}"
    found = f"{eid} is not an engine of {shown} ({', '.join(engines) or brick.engine})"
    stated, steps = no_recipe(brick.data), recipe(brick.data)
    if stated is not None:
        return f"{found}, and {not_added(brick.data)}"
    if steps is None:
        return found if engines else (f"{eid}, but {shown} declares no engines: its one engine is "
                                      f"{brick.engine}")
    if not engine_in_range(eid, steps.get("engines")):
        return f"{found}, and its recipe adds {range_text(steps.get('engines'))} only"
    add = f"{found}; add it: gmctl engine add {brick.id} {eid}"
    return add if release is None else (f"{add} --release {release}"
                                        f"{publisher_limit(brick.data, release)}")


def not_added(brick_data):
    """Why no version may be added to a brick without a recipe."""
    form, reason = no_recipe(brick_data) or ("none", "brick.yaml says nothing of it")
    return f"no version may be added{' yet' if form == 'not_yet' else ''}: {reason}"


def publisher_limit(brick_data, release):
    """What an APT repository does to an old release; empty for another
    publisher (master spec 4.5)."""
    sources = _dict(_dict(recipe(brick_data)).get("sources"))
    first = _dict(next(iter(sources.values()), None))
    return (f" (its repository keeps a line's last releases only: when {release} is no longer "
            "there, review the scenario for a release that is)") if first.get("type") == "apt" \
        else ""


def _pair_refusal(brick, pair):
    """Why the brick's engine has no image upgrading it to `pair`, or None."""
    engine, shown = brick.engine, f"brick {brick.id} {brick.version}"
    if ENGINE_FILES_KEY not in brick.data:
        pair_with = _dict(brick.engine_entry).get("pair_with")
        pair_with = [engine_id(e) for e in pair_with] if isinstance(pair_with, list) else []
        return None if pair in pair_with else (
            f".pair: {pair} is not in engine {engine}'s pair_with "
            f"({', '.join(e for e in pair_with if e) or 'none'})")
    record = pair_record(brick.data, engine, pair)
    command = _pair_command(brick.id, engine, pair)
    if record is None:
        return f".pair: no upgrade image from {engine} to {pair} in {shown}; {command}"
    image = f".pair: the upgrade image from {engine} to {pair}"
    if pair_moved(brick.data, record):
        engines = brick_engines(brick.data)
        return (f"{image} was proven at {record['from'].get('release')} and "
                f"{record['to'].get('release')}, and the brick has {engines[engine].get('minor')} "
                f"and {engines[pair].get('minor')}; {command}")
    state = proof(brick.data, record)
    if state == ABSENT:
        return f"{image} is not proven; {command}"
    if state == STALE:
        return (f"{image} was proven on brick {brick.id} {record['proven'].get('brick')}, and the "
                f"brick is now {brick.version}; {command}")
    return None


def _pair_command(brick_id, engine, pair):
    return f"gmctl engine add {brick_id} {engine} --upgrade-to {pair}"


# --- The brick check --------------------------------------------------------

def _check_brick_engines(data, brick_dir, base, label, out):
    """A brick's engines, in `brick.yaml`'s own `engines:` (v1.2 master spec
    5.2; capture W1 §1.1) or one file each (v1.4.1 capture W1 §3.1), and
    its recipe: a brick with engines has a default engine and no
    technology.version, one current engine, which is the default; each
    one's fields. A brick without engines keeps technology.version, its one
    implicit engine. `data` is `brick.yaml`'s, not joined."""
    technology = _dict(data.get("technology"))
    out.extend(_form_problems(data, brick_dir, base))
    joined = join_engine_files(data, brick_dir)
    _check_additions(data, ENGINE_FILES_KEY in joined, brick_dir, label, out)
    if not has_engines(joined):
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
    if "engines" in data:
        _check_engine_list(data, brick_dir, base, label, out)
    else:
        _check_engine_files(data, brick_dir, base, out)
    entries, engines = joined["engines"], brick_engines(joined)
    _check_pair_paths(data, entries, label, out)
    current = [engine_id(e.get("engine")) for e in entries
               if isinstance(e, dict) and e.get("status") == "current"]
    if len(current) != 1:
        out.append(f"{label}: engines: {len(current)} entries of status current; exactly one, "
                   "the default engine (master spec 5.2)")
    elif default is not None and current[0] != default:
        out.append(f"{label}: technology.default_engine: {default}, but the current engine is "
                   f"{current[0]}")
    if default is not None and default not in engines:
        out.append(f"{label}: technology.default_engine: {default} is not an engine of the "
                   "brick (engines:)")


def _check_engine_list(data, brick_dir, base, label, out):
    """The entries of `brick.yaml`'s own `engines:`."""
    seen, suffixes = [], set()
    engines = brick_engines(data)
    for i, entry in enumerate(data["engines"]):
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
        if entry.get("status") == "current" and entry.get("built") is not True:
            out.append(f"{label}: {p}.built: the current engine is built at every release "
                       "(built: true)")
        _check_engine_fields(entry, eid, f"{label}: {p}.", f"{p}.", brick_dir, base, suffixes, out)
        _check_engine_source(entry.get("source"), f"{label}: {p}.source", None, out)
        for key in ("proven", "reads"):
            if key in entry:
                out.append(f"{label}: {p}.{key}: only in a version's own file "
                           f"({ENGINE_FOLDER}/<engine>.yaml; v1.4.1 capture W1 §3.1)")
        pair_with = entry.get("pair_with")
        if "pair_with" in entry and not isinstance(pair_with, list):
            out.append(f"{label}: {p}.pair_with: not a list of engines")
        for other in pair_with if isinstance(pair_with, list) else []:
            oid = engine_id(other)
            if oid is None or oid not in engines:
                out.append(f"{label}: {p}.pair_with: {other!r} is not an engine of the brick")
            elif oid == eid:
                out.append(f"{label}: {p}.pair_with: {oid} is the engine itself")


def _check_engine_files(data, brick_dir, base, out):
    """The files of the brick's `engines/`, each problem under its file's name;
    a version not proven, or a pair whose releases moved, is none."""
    files = _read_engine_files(brick_dir)
    have = {f.ids[0] for f in files if len(f.ids) == 1}
    suffixes = set()
    for found in files:
        label = _rel(found.path, base)
        if found.problem is not None:
            out.append(f"{label}: {found.problem}")
        elif len(found.ids) == 1:
            _check_version_file(found.data, found.path.stem, label, brick_dir, base, recipe(data),
                                suffixes, out)
        elif found.ids:
            _check_pair_file(found.data, found.path.stem, label, have, out)
        else:
            out.append(f"{label}: named neither <engine>.yaml, a version, nor <from>-<to>.yaml, "
                       "an upgrade image")


def _check_version_file(entry, name, label, brick_dir, base, steps, suffixes, out):
    """A version's file against §3.1's table; `steps` the brick's recipe, or
    None."""
    for key in entry:
        if key == "pair_with":
            out.append(f"{label}: pair_with: an upgrade image has its own file "
                       f"({ENGINE_FOLDER}/<from>-<to>.yaml)")
        elif key not in VERSION_KEYS:
            out.append(f"{label}: {key}: not a key of a version's file")
    out.extend(f"{label}: {key}: missing" for key in VERSION_REQUIRED if key not in entry)
    eid = entry.get("engine")
    if "engine" in entry and not _is_quoted_number(eid):
        out.append(f"{label}: engine: {eid!r} is not a quoted dotted number (\"{name}\")")
    elif "engine" in entry and eid != name:
        out.append(f"{label}: engine: {eid} is not the file's name, {name}")
    if entry.get("status") == "current" and entry.get("built", True) is not True:
        out.append(f"{label}: built: the current engine is built at every release")
    _check_engine_fields(entry, engine_id(eid), f"{label}: ", f"{label}: ", brick_dir, base,
                         suffixes, out)
    if "source" in entry:
        source = entry["source"]
        _check_engine_source(source, f"{label}: source", _dict(steps).get("sources"), out)
        if not isinstance(source, dict) or set(source) != {"kind", "packages"}:
            out.append(f"{label}: source: not exactly {{kind, packages}}")
    line = _dict(steps).get("line")
    if _is_count(line) and engine_id(eid) and len(engine_key(eid)) != line:
        out.append(f"{label}: engine: {eid} is not made of {line} number(s) (additions.line)")
    if "proven" in entry:
        _check_proven(entry["proven"], label, out)
    if "notes" in entry and not _is_text(entry["notes"]):
        out.append(f"{label}: notes: not an anchor of docs/gm.md (\"#engine-{name}\")")
    reads = entry.get("reads")
    if "reads" in entry and not (isinstance(reads, dict) and reads):
        out.append(f"{label}: reads: not a map of product -> engine range "
                   "({postgresql: \">=13\"})")
    for product, spec in _dict(reads).items():
        problem = "not a product's name" if not _is_text(product) else engine_range_problem(spec)
        if problem is not None:
            out.append(f"{label}: reads.{product}: {problem}")


def _check_engine_fields(entry, eid, at, inside, brick_dir, base, suffixes, out):
    """The fields an engine has in both forms, when it has them; `at` opens
    each problem, `inside` names the entry beside a missing file."""
    status = entry.get("status")
    if "status" in entry and status not in ENGINE_STATUSES:
        out.append(f"{at}status: {status} is not one of {', '.join(ENGINE_STATUSES)}")
    if "minor" in entry and eid is not None and not is_release(entry["minor"], eid):
        out.append(f"{at}minor: {entry['minor']!r} is not a quoted release of engine {eid} "
                   f"(\"{eid}.<n>\")")
    eol = entry.get("upstream_eol")
    if eol is not None and not isinstance(eol, datetime.date):
        out.append(f"{at}upstream_eol: {eol!r} is not YYYY-MM-DD")
    suffix = entry.get("image_suffix")
    if "image_suffix" in entry:
        if not (isinstance(suffix, str) and IMAGE_SUFFIX_RE.match(suffix)):
            out.append(f"{at}image_suffix: {suffix!r} is not lowercase letters, digits, dots and "
                       "hyphens (pg13)")
        elif suffix in suffixes:
            out.append(f"{at}image_suffix: {suffix} is another engine's")
        else:
            suffixes.add(suffix)
    for key in ("built", "managed"):
        if key in entry and not isinstance(entry[key], bool):
            out.append(f"{at}{key}: not a boolean")
    knobs = entry.get("knobs")
    if "knobs" in entry and not (isinstance(knobs, dict)
                                 and all(isinstance(v, dict) for v in knobs.values())):
        out.append(f"{at}knobs: not a map of setting -> the fields that differ "
                   "({password_encryption: {default: md5}})")
    removed = entry.get("settings_removed_after")
    if "settings_removed_after" in entry and not (
            isinstance(removed, list) and all(isinstance(s, str) for s in removed)):
        out.append(f"{at}settings_removed_after: not a list of setting names")
    build = entry.get("build")
    if "build" in entry:
        dockerfile = _dict(build).get("dockerfile")
        path = _inside(brick_dir, dockerfile) if isinstance(dockerfile, str) else None
        if not isinstance(build, dict) or set(build) != {"dockerfile"}:
            out.append(f"{at}build: not {{dockerfile: <path in the brick folder>}}")
        elif path is None:
            out.append(f"{at}build.dockerfile: {dockerfile!r} is not a path in the brick folder")
        elif not path.is_file():
            out.append(f"{_rel(brick_dir / dockerfile, base)}: missing file "
                       f"({inside}build.dockerfile)")


def _check_engine_source(source, at, sources, out):
    """An engine's `source` (v1.2 capture W1 §1.1): {kind, packages}, each
    package keyed by a Dockerfile build argument; `sources` the recipe's,
    whose names `kind` takes, or None."""
    if source is None:
        return
    if not isinstance(source, dict):
        out.append(f"{at}: not {{kind, packages}}")
        return
    kind = source.get("kind")
    if "kind" in source:
        if isinstance(sources, dict):
            if not isinstance(kind, str) or kind not in sources:
                out.append(f"{at}.kind: {kind} is not one of {', '.join(map(str, sources))} "
                           "(additions.sources)")
        elif not (isinstance(kind, str) and SOURCE_NAME_RE.match(kind)):
            out.append(f"{at}.kind: {kind!r} is not a lowercase name (pgdg)")
    packages = source.get("packages")
    if "packages" in source and not isinstance(packages, dict):
        out.append(f"{at}.packages: not a map of build argument -> package version")
    for arg, version in packages.items() if isinstance(packages, dict) else ():
        problem = _build_arg_problem(arg)
        if problem is not None:
            out.append(f"{at}.packages.{arg}: {problem}")
        if not isinstance(version, str):
            out.append(f"{at}.packages.{arg}: {version!r} is not a quoted package version")


def _build_arg_problem(arg):
    """Why a name is not a build argument a brick may take, or None."""
    if not (isinstance(arg, str) and ENGINE_BUILD_ARG_RE.match(arg)):
        return "not a build argument's name ([A-Z][A-Z0-9_]*)"
    if arg in ENGINE_RESERVED_BUILD_ARGS:
        return f"reserved for the build itself ({', '.join(ENGINE_RESERVED_BUILD_ARGS)})"
    if arg == PAIR_BUILD_ARG or arg.startswith(f"{PAIR_BUILD_ARG}_"):
        return "PAIR, PAIR_SOURCE and PAIR_* are the pair build's own (capture W3 §14.1)"
    if arg in TEST_NAMES or arg.startswith(TEST_NAME_PREFIXES):
        return (f"a name the brick's test reads ({', '.join(TEST_NAMES)}, "
                f"{', '.join(f'{p}*' for p in TEST_NAME_PREFIXES)}; v1.4.1 capture W1 §3.5)")
    return None


def _is_quoted_number(value):
    return isinstance(value, str) and ENGINE_ID_RE.match(value) is not None


def is_release(value, eid):
    """Whether a value is a quoted release of engine `eid`, `<eid>.<n>`."""
    return _is_quoted_number(value) and value.startswith(f"{eid}.")


def _is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _check_proven(proven, label, out):
    """`proven` (capture W1 §3.2), of a version or a pair."""
    if not isinstance(proven, dict):
        out.append(f"{label}: proven: not {{{', '.join(PROVEN_KEYS)}}} (absent until tested)")
        return
    out.extend(f"{label}: proven.{key}: not a key of proven" for key in proven
               if key not in PROVEN_KEYS)
    by = proven.get("by")
    required = PROVEN_KEYS[:3] if by == "release" else PROVEN_KEYS
    out.extend(f"{label}: proven.{key}: missing" for key in required if key not in proven)
    if "by" in proven and by not in PROVEN_BY:
        out.append(f"{label}: proven.by: {by} is not one of {', '.join(PROVEN_BY)}")
    if "brick" in proven and not _is_quoted_number(proven["brick"]):
        out.append(f"{label}: proven.brick: {proven['brick']!r} is not a quoted brick version "
                   "(\"0.10.0\")")
    if "date" in proven and not isinstance(proven["date"], datetime.date):
        out.append(f"{label}: proven.date: {proven['date']!r} is not YYYY-MM-DD")
    if "passed" in proven and not _is_count(proven["passed"]):
        out.append(f"{label}: proven.passed: {proven['passed']!r} is not a count of 1 or more")
    skipped = proven.get("not_applicable")
    if "not_applicable" in proven and not (isinstance(skipped, list)
                                           and all(map(_is_text, skipped))):
        out.append(f"{label}: proven.not_applicable: not a list of texts; may be []")


def _check_pair_file(record, name, label, have, out):
    """A pair's file (capture W1 §3.3); `have` the versions with a file."""
    out.extend(f"{label}: {key}: not a key of an upgrade image's file" for key in record
               if key not in PAIR_KEYS)
    for end in PAIR_KEYS[:2]:
        side = record.get(end)
        if end not in record:
            out.append(f"{label}: {end}: missing")
        elif not (isinstance(side, dict) and set(side) == {"engine", "release"}
                  and _is_quoted_number(side["engine"])
                  and is_release(side["release"], side["engine"])):
            out.append(f"{label}: {end}: not {{engine: \"15\", release: \"15.20\"}}, both quoted")
        elif side["engine"] not in have:
            out.append(f"{label}: {end}: {side['engine']} has no file "
                       f"({ENGINE_FOLDER}/{side['engine']}.yaml)")
    ids = _pair_ids(record)
    if None not in ids:
        if "-".join(ids) != name:
            out.append(f"{label}: from and to: {'-'.join(ids)} is not the file's name, {name}")
        if engine_key(ids[0]) >= engine_key(ids[1]):
            out.append(f"{label}: from: {ids[0]} is not lower than {ids[1]}")
    if "proven" in record:
        _check_proven(record["proven"], label, out)


# --- The recipe's shape (capture W1 §3.5) ------------------------------------

RECIPE_REQUIRED = ("engines", "line", "sources", "packages", "release", "image_suffix", "test")
RECIPE_OPTIONAL = ("eol", "inspect", "reads", "note")
SOURCE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
SOURCE_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
RELEASE_TOKEN = "{release}"
GITHUB_TAKES = ("version", "sha256")


@dataclass(frozen=True)
class SourceType:
    """What a recipe says for one type of source."""
    keys: tuple                     # the source's, beside type; all required
    package_required: tuple         # a package entry's
    package_optional: tuple


SOURCE_TYPES = {
    "apt": SourceType(("url", "suite", "component"), ("name",), ("version", "engines")),
    "github": SourceType(("repo",), ("take",), ("asset", "engines")),
}


def _check_additions(data, with_files, brick_dir, label, out):
    """`additions:`, when present: a recipe, or the reason there is none."""
    if "additions" not in data:
        return
    at = f"{label}: additions"
    block = data["additions"]
    forms = [form for form in NO_RECIPE_FORMS if form in block] if isinstance(block, dict) else []
    if not isinstance(block, dict) or not block or (forms and len(block) > 1):
        out.append(f"{at}: a recipe, none or not_yet: exactly one")
        return
    if forms:
        if not _is_text(block[forms[0]]):
            out.append(f"{at}.{forms[0]}: an empty reason: say why no version may be added")
        return
    if not with_files:
        out.append(f"{at}: a recipe needs the brick's versions as files "
                   f"({ENGINE_FOLDER}/<engine>.yaml)")
    out.extend(f"{at}.{key}: missing" for key in RECIPE_REQUIRED if key not in block)
    out.extend(f"{at}.{key}: not a key of a recipe" for key in block
               if key not in RECIPE_REQUIRED + RECIPE_OPTIONAL)
    problem = engine_range_problem(block["engines"]) if "engines" in block else None
    if problem is not None:
        out.append(f"{at}.engines: {problem}")
    if "line" in block and not _is_count(block["line"]):
        out.append(f"{at}.line: {block['line']!r} is not a count of numbers (1 for \"15\", 2 for "
                   "\"3.13\")")
    kind = _check_recipe_sources(block["sources"], f"{at}.sources", out) \
        if "sources" in block else None
    if "packages" in block:
        _check_recipe_packages(block["packages"], kind, f"{at}.packages", out)
    if "release" in block and block["release"] not in list(_dict(block.get("packages"))):
        out.append(f"{at}.release: {block['release']!r} is not an argument of packages")
    suffix = block.get("image_suffix")
    if "image_suffix" in block and not (
            isinstance(suffix, str) and RELEASE_TOKEN in suffix
            and IMAGE_SUFFIX_RE.match(suffix.replace(RELEASE_TOKEN, "1.0"))):
        out.append(f"{at}.image_suffix: {suffix!r} is not an image suffix holding "
                   f"{RELEASE_TOKEN} (\"pg{RELEASE_TOKEN}\")")
    if "eol" in block and not _is_text(block["eol"]):
        out.append(f"{at}.eol: not a product's name at the end-of-life publisher")
    if "inspect" in block:
        path = _inside(brick_dir, block["inspect"])
        if path is None or not path.is_file() or not os.access(path, os.X_OK):
            out.append(f"{at}.inspect: {block['inspect']!r} is not an executable file of the "
                       "brick")
    if "test" in block:
        _check_recipe_test(block["test"], brick_dir, f"{at}.test", out)
    if "reads" in block:
        _check_recipe_reads(block["reads"], f"{at}.reads", out)
    if "note" in block and not (_is_text(block["note"]) and len(block["note"].splitlines()) == 1):
        out.append(f"{at}.note: not one sentence, on one line")


def _check_recipe_reads(reads, at, out):
    """`reads` (capture W2 §1.3): product to a range, or to a list of
    {engines, range}, `engines` optional."""
    if not isinstance(reads, dict) or not reads:
        out.append(f"{at}: not a map of product -> its versions ({{postgresql: \">=13\"}})")
        return
    for product, spec in reads.items():
        if not _is_text(product):
            out.append(f"{at}.{product}: not a product's name")
        if not _is_reads_list(spec):
            problem = engine_range_problem(spec)
            if problem is not None:
                out.append(f"{at}.{product}: {problem}")
            continue
        for i, entry in enumerate(spec):
            where = f"{at}.{product}[{i}]"
            _check_keys(entry, ("range",), ("engines",), where, out)
            for key in ("range", "engines"):
                problem = engine_range_problem(entry[key]) if key in entry else None
                if problem is not None:
                    out.append(f"{where}.{key}: {problem}")


def _check_recipe_test(test, brick_dir, at, out):
    if not isinstance(test, dict) or set(test) != {"script", "needs"}:
        out.append(f"{at}: not {{script, needs}}")
        return
    path = _inside(brick_dir, test["script"])
    if path is None or not path.is_file():
        out.append(f"{at}.script: {test['script']!r} is not a file of the brick")
    if not (isinstance(test["needs"], list) and all(map(_is_text, test["needs"]))):
        out.append(f"{at}.needs: not a list of brick ids; may be []")


def _check_recipe_sources(sources, at, out):
    """Checks `sources`; the SourceType of the first, the one the command
    asks, or None."""
    if not isinstance(sources, dict) or not sources:
        out.append(f"{at}: not a map of name -> {{type, ...}}")
        return None
    for name, source in sources.items():
        if not (isinstance(name, str) and SOURCE_NAME_RE.match(name)):
            out.append(f"{at}.{name}: not a lowercase name (pgdg)")
        kind = SOURCE_TYPES.get(str(_dict(source).get("type")))
        if kind is None:
            out.append(f"{at}.{name}.type: {_dict(source).get('type')} is not one of "
                       f"{', '.join(SOURCE_TYPES)}")
            continue
        _check_keys(source, ("type",) + kind.keys, (), f"{at}.{name}", out)
        for key in kind.keys:
            if key in source:
                _check_recipe_text(source[key], (ENGINE_TOKEN,) if key != "repo" else (),
                                   f"{at}.{name}.{key}", out)
        if _is_text(source.get("repo")) and not SOURCE_REPO_RE.match(source["repo"]):
            out.append(f"{at}.{name}.repo: {source['repo']} is not <owner>/<name>")
    return SOURCE_TYPES.get(str(_dict(next(iter(sources.values()))).get("type")))


def _check_recipe_packages(packages, kind, at, out):
    if not isinstance(packages, dict) or not packages:
        out.append(f"{at}: not a map of build argument -> what it takes")
        return
    for arg, entries in packages.items():
        problem = _build_arg_problem(arg)
        if problem is not None:
            out.append(f"{at}.{arg}: {problem}")
        if entries == []:
            out.append(f"{at}.{arg}: an empty list")
        for i, entry in enumerate(entries if isinstance(entries, list) else [entries]):
            where = f"{at}.{arg}[{i}]" if isinstance(entries, list) else f"{at}.{arg}"
            if not isinstance(entry, dict):
                out.append(f"{where}: not a mapping")
            elif kind is not None:
                _check_recipe_package(entry, kind, where, out)


def _check_recipe_package(entry, kind, at, out):
    _check_keys(entry, kind.package_required, kind.package_optional, at, out)
    if "engines" in entry:
        problem = engine_range_problem(entry["engines"])
        if problem is not None:
            out.append(f"{at}.engines: {problem}")
    for key, tokens in (("name", (ENGINE_TOKEN,)), ("version", ()),
                        ("asset", (ENGINE_TOKEN, RELEASE_TOKEN))):
        if key in entry:
            _check_recipe_text(entry[key], tokens, f"{at}.{key}", out)
    if "take" in entry:
        if entry["take"] not in GITHUB_TAKES:
            out.append(f"{at}.take: {entry['take']} is not one of {', '.join(GITHUB_TAKES)}")
        elif entry["take"] == "sha256" and "asset" not in entry:
            out.append(f"{at}.asset: missing (take: sha256)")


def _check_keys(value, required, optional, at, out):
    out.extend(f"{at}.{key}: missing" for key in required if key not in value)
    out.extend(f"{at}.{key}: not one of {', '.join(required + optional)}" for key in value
               if key not in required + optional)


def _check_recipe_text(value, tokens, at, out):
    """A text of the recipe, with no token but `tokens`."""
    if not _is_text(value):
        out.append(f"{at}: {value!r} is not a quoted text")
        return
    rest = value
    for token in tokens:
        rest = rest.replace(token, "")
    if "{" in rest or "}" in rest:
        out.append(f"{at}: {value}: no token but {' and '.join(tokens)} may stand here" if tokens
                   else f"{at}: {value}: no token may stand here")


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


# --- `gmctl engine list` and `show` (capture W1 §3.8) -------------------------

LIST_WIDTHS = (8, 14, 9, 16)        # version, release, support, end of life


def list_line(*cells):
    """One version's line, its cells in columns but the last."""
    return "  " + "  ".join([c.ljust(w) for c, w in zip(cells[:-1], LIST_WIDTHS)]
                            + [cells[-1]]).rstrip()


def list_title(brick):
    """The line that opens a brick's versions."""
    technology = _dict(brick.get("technology"))
    return f"{brick.get('id')} {brick.get('version')} ({technology.get('name')})"


def _proof_text(brick, record, add, retest):
    """`list`'s last column: `add` and `retest`, the commands that prove."""
    state = proof(brick, record)
    if ENGINE_FILES_KEY not in brick:
        return "-"
    if state == ABSENT:
        return f"not proven: {add}"
    return f"addition on {record['proven'].get('brick')}: {retest}" if state == STALE else state


def _list_brick(brick):
    bid, engines = brick.get("id"), brick_engines(brick)
    lines = [list_title(brick)]
    if not engines:
        lines.append(list_line(str(default_engine(brick)), "-", "current", "-", "-"))
    for eid, entry in engines.items():
        eol = entry.get("upstream_eol")
        lines.append(list_line(
            eid, str(entry.get("minor") or "-"), str(entry.get("status") or "-"),
            f"until {eol}" if eol else "-",
            _proof_text(brick, entry, f"gmctl engine add {bid} {eid}",
                        f"gmctl engine test {bid} {eid}")))
    for eid, entry in engines.items():
        for pair in map(engine_id, entry.get("pair_with") or []):
            record = pair_record(brick, eid, pair)
            command = _pair_command(bid, eid, pair)
            releases = [_dict(_dict(record).get(end)).get("release")
                        or _dict(engines.get(of)).get("minor")
                        for end, of in (("from", eid), ("to", pair))]
            proven = f"its releases moved: {command}" if record and pair_moved(brick, record) \
                else _proof_text(brick, record, command, command)
            lines.append(list_line(f"{eid} to {pair}", " to ".join(map(str, releases)), "", "",
                                   proven))
    steps = recipe(brick)
    last = not_added(brick) if steps is None \
        else f"may be added: {range_text(steps.get('engines'))}"
    return lines + [f"  {last}"]


def list_text(bricks):
    """The versions of each brick, their support, what proves them, and what
    may be added; `bricks` as load_brick gives them."""
    return "\n".join(line for brick in bricks for line in _list_brick(brick))


def choose_version(definition, engine, pair=None):
    """Set a brick Definition's engine, and its pair, proven or not; GmError
    naming those it has otherwise."""
    shown = f"brick {definition.id} {definition.version}"
    have = list(brick_engines(definition.data)) or [definition.engine]
    if engine not in have:
        raise GmError(f"{engine} is not an engine of {shown} ({', '.join(have)})")
    definition.engine = engine
    if pair is None:
        return
    pairs = [engine_id(e) for e in _dict(definition.engine_entry).get("pair_with") or []]
    if pair not in pairs:
        raise GmError(f"{pair} is not paired with engine {engine} in {shown} "
                      f"({', '.join(pairs) or 'none'})")
    definition.pair = pair


def _shell_name(text):
    return re.sub(r"[^A-Z0-9]", "_", str(text).upper())


def _shell_value(value):
    """A field's value as text: a switch as PostgreSQL writes it, a map or a
    list as JSON."""
    if isinstance(value, bool):
        return "on" if value else "off"
    return json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value)


def show_text(definition):
    """One version, and its pair when set, as `NAME=value` lines a shell
    evaluates. A brick without versions shows its implicit engine."""
    data, engines = definition.data, brick_engines(definition.data)
    entry = _dict(definition.engine_entry)
    source = _dict(entry.get("source"))
    lines = [("ENGINE", definition.engine),
             ("RELEASE", entry.get("minor") if engines else definition.engine),
             ("STATUS", entry.get("status") if engines else "current"),
             ("UPSTREAM_EOL", entry.get("upstream_eol") or ""),
             ("PROVEN", proof(data, entry)),
             ("IMAGE", image_key(definition)),
             ("SOURCE", source.get("kind") or ""),
             ("MANAGED", "yes" if entry.get("managed") is True else "no"),
             ("SETTINGS_REMOVED_AFTER", " ".join(entry.get("settings_removed_after") or []))]
    for setting, fields in _dict(entry.get("knobs")).items():
        lines += [(f"KNOB_{_shell_name(setting)}_{_shell_name(name)}", _shell_value(value))
                  for name, value in fields.items()]
    lines += [(f"READS_{_shell_name(product)}", range_text(spec))
              for product, spec in _dict(entry.get("reads")).items()]
    args = {arg for e in engines.values()
            for arg in _dict(_dict(e.get("source")).get("packages"))}
    lines += [(arg, _dict(source.get("packages")).get(arg, "")) for arg in sorted(args)]
    pair = definition.pair
    lines += [("PAIR", pair or ""),
              ("PAIR_RELEASE", _dict(engines.get(pair)).get("minor") or ""),
              ("PAIR_PROVEN", proof(data, pair_record(data, definition.engine, pair))
               if pair else "")]
    return "\n".join(f"{name}={shlex.quote(str(value))}" for name, value in lines)
