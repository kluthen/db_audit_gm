"""Merge fixture-fogbank's planted overlays into a copy of the fixture (v1.3
build plan chunk 7; tools/tests/fault-engines-test.sh, group move).

The committed fixture stays as its own tests use it; the move's faults are
planted on a copy, from the overlays under planted/<name>/, merged in the
order given:
- `scenario.yaml`, a fragment: `fault_instances:` and `issues:` appended
  to the copy's lists, and `nodes:`, a map of node name to the fields
  merged into that node (maps merged key by key, any other value
  replacing the copy's): archive's data, db's parameter set;
- `gm/answer-key.yaml`, a fragment: `instances:` appended;
- any other file, at its scenario path, copied over the copy's (a seed
  postgresql.conf, a data file).
The difficulty score follows the instances. The copy's README is not
regenerated. The loader never reads planted/.

move-source (archive's data) comes first: the move's faults plant on it.

Usage: python3 merge.py <copy of the fixture> <overlay> [<overlay> ...]
"""

import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
FRAGMENTS = ("scenario.yaml", "gm/answer-key.yaml")


def _load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _dump(data, path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=100)


def _deep_merge(target, fragment):
    for key, value in fragment.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _deep_merge(target[key], value)
        else:
            target[key] = value


def merge(copy, names, overlays=HERE):
    copy, overlays = Path(copy), Path(overlays)
    scenario = _load(copy / "scenario.yaml")
    key = _load(copy / "gm" / "answer-key.yaml")
    nodes = {n["name"]: n for n in scenario["nodes"]}
    for name in names:
        overlay = overlays / name
        if not overlay.is_dir():
            raise SystemExit(f"merge: no overlay {overlay}")
        fragment = _load(overlay / "scenario.yaml") or {}
        for node, fields in (fragment.get("nodes") or {}).items():
            if node not in nodes:
                raise SystemExit(f"merge: {name}: no node {node} in the fixture")
            _deep_merge(nodes[node], fields)
        for field in ("fault_instances", "issues"):
            scenario[field] = list(scenario.get(field) or []) + list(fragment.get(field) or [])
        if (overlay / "gm" / "answer-key.yaml").exists():
            entries = _load(overlay / "gm" / "answer-key.yaml") or {}
            key["instances"] = list(key.get("instances") or []) + list(entries.get("instances") or [])
        for path in sorted(overlay.rglob("*")):
            rel = path.relative_to(overlay).as_posix()
            if path.is_file() and rel not in FRAGMENTS:
                (copy / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copy / rel)
    scenario["difficulty"]["score"] = len(scenario["fault_instances"])
    _dump(scenario, copy / "scenario.yaml")
    _dump(key, copy / "gm" / "answer-key.yaml")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    merge(sys.argv[1], sys.argv[2:])
