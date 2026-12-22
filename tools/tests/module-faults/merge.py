"""Plant the module's faults on a copy of tarnbeck-outdoor-campaign (v1.4
build plan chunk 6; capture W2 section 2.4; tools/tests/fault-engines-test.sh,
group module).

A game of the catalogue's scenarios never carries the module: a scenario
chooses the plpgsql option and copies the module's files itself (master
spec 6.2). This does the GM's copy, on a throwaway copy of the campaign:
- `plpgsql` added to the options of `db` and `reporting`;
- the shop's module file (domains/shop/data/plpgsql.sql) appended to db's
  data file, after a `\\connect shop`, and the sales reporting purpose's
  target file (material/target/plpgsql.sql) to reporting's;
- the purpose's runner file (material/runner/plpgsql.yaml) merged into
  bi's jobs.yaml and queries.yaml (their last top-level key, appended);
- the scenario's own fault instances, issues and answer-key entries
  dropped (the expired shop_etl of its f5 would end the module job's
  runs, and every instance is a minute of the run), the difficulty score
  following the instances;
- then each named fault's overlay, tools/tests/module-faults/<fault id>/:
  `scenario.yaml` (`fault_instances:` and `issues:`) and `answer-key.yaml`
  (`instances:`), appended as tools/tests/planted.py appends them.
The loader never reads this folder. The copy's README is not regenerated.

Usage: python3 merge.py <copy of the campaign> <fault id> [<fault id> ...]
"""

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SHOP_FILE = REPO / "domains/shop/data/plpgsql.sql"
PURPOSE = REPO / "purposes/shop-sales-reporting/material"
OPTION = "plpgsql"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _dump(data, path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=100)


def _append_text(path, text):
    old = path.read_text(encoding="utf-8")
    path.write_text(old + ("" if old.endswith("\n") else "\n") + text, encoding="utf-8")


def _append_yaml_items(path, module_file, key):
    """The module file's `key:` block's lines appended to the node file,
    whose last top-level key must be `key:` as well."""
    body, inside = [], False
    for line in module_file.read_text(encoding="utf-8").splitlines():
        if line and not line[0].isspace() and not line.startswith("#"):
            inside = line.rstrip() == f"{key}:"
            continue
        if inside and line.strip() and not line.lstrip().startswith("#"):
            body.append(line)
    tops = [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()
            if line and not line[0].isspace() and not line.startswith("#")]
    if not tops or tops[-1] != f"{key}:":
        raise SystemExit(f"merge: {path}: its last top-level key is not {key}:")
    _append_text(path, "\n".join(body) + "\n")


def module_copy(copy):
    scenario = _load(copy / "scenario.yaml")
    nodes = {n["name"]: n for n in scenario["nodes"]}
    for name, files in (("db", [("\\connect shop\n" + SHOP_FILE.read_text(encoding="utf-8"))]),
                        ("reporting", [(PURPOSE / "target/plpgsql.sql").read_text(encoding="utf-8")])):
        node = nodes[name]
        node["options"] = list(node.get("options") or []) + [OPTION]
        _append_text(copy / node["data"]["file"], "\n".join(files))
    runner = PURPOSE / "runner/plpgsql.yaml"
    _append_yaml_items(copy / "nodes/bi/jobs.yaml", runner, "jobs")
    _append_yaml_items(copy / "nodes/bi/queries.yaml", runner, "queries")
    scenario["fault_instances"] = []
    scenario["issues"] = []
    _dump(scenario, copy / "scenario.yaml")
    key = _load(copy / "gm/answer-key.yaml")
    key["instances"] = []
    _dump(key, copy / "gm/answer-key.yaml")


def plant(copy, ids, overlays=HERE):
    scenario = _load(copy / "scenario.yaml")
    key = _load(copy / "gm/answer-key.yaml")
    for fid in ids:
        overlay = Path(overlays) / fid
        if not overlay.is_dir():
            raise SystemExit(f"merge: no overlay {overlay}")
        fragment = _load(overlay / "scenario.yaml")
        for field in ("fault_instances", "issues"):
            scenario[field] = list(scenario.get(field) or []) + list(fragment.get(field) or [])
        entries = _load(overlay / "answer-key.yaml")
        key["instances"] = list(key.get("instances") or []) + list(entries.get("instances") or [])
    scenario.setdefault("difficulty", {})["score"] = len(scenario["fault_instances"])
    _dump(scenario, copy / "scenario.yaml")
    _dump(key, copy / "gm/answer-key.yaml")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    target = Path(sys.argv[1])
    module_copy(target)
    plant(target, sys.argv[2:])
