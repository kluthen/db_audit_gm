#!/bin/sh
# Change check, a provider-move's "Jobs carried" into managed (v1.3 master
# spec 9.2; capture W2 §2.10): each listed job runs from its new place, a
# scheduler node. Its entry sets `on:` to that scheduler node, where it runs
# as root.
# CHANGE_CHECK_EXPECT: {jobs: [{runs: <text>}]}. For each, a job of the
# node's jobs.yaml whose query (queries.yaml's entry for its key, and the
# builder's or script's file it names) holds `runs`, one of its connections
# on the change's to.node (the schedule's target, or where `repoint` sent
# it), has a `run ... phase=end status=ok` line in the scheduler's log after
# CHANGE_HANDOVER_AT. Exit 0 when every one has, 1 naming each that has
# not, 2 on an error (a missing key, no scheduler here).
set -u
command -v python3 >/dev/null 2>&1 || { echo "not a scheduler node: no python3 on $(hostname)."; exit 2; }
exec python3 -I - <<'PY'
import json
import os
import socket
import sys

def done(code, line):
    print(line)
    sys.exit(code)

try:
    import yaml
    from gm_scheduler.control import STATE_FILE
    from gm_scheduler.runner import load_config
    from gm_scheduler.textlog import completed_runs
except ImportError as exc:
    done(2, f"not a scheduler node: {exc}")

node = os.environ.get("CHANGE_TO_NODE") or ""
since = os.environ.get("CHANGE_HANDOVER_AT") or ""
if not node:
    done(2, "CHANGE_TO_NODE is empty: no target to run the jobs on.")
if not since:
    done(2, "CHANGE_HANDOVER_AT is empty: the game's first hand-over is unknown.")
try:
    expect = json.loads(os.environ.get("CHANGE_CHECK_EXPECT") or "{}")
except ValueError:
    done(2, "CHANGE_CHECK_EXPECT is not JSON.")
wanted = (expect.get("jobs") if isinstance(expect, dict) else None) or []
if not isinstance(wanted, list) or not wanted:
    done(2, "the check's expect names no jobs (expect: {jobs: [{runs: <text>}]}).")
for i, item in enumerate(wanted):
    if not (isinstance(item, dict) and isinstance(item.get("runs"), str) and item["runs"]):
        done(2, f"expect.jobs[{i}]: not {{runs: <text>}}.")


def read_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


try:
    cfg = load_config()
    jobs = read_yaml(cfg["jobs"]).get("jobs") or []
    queries = read_yaml(os.path.join(cfg["repository"], "queries.yaml")).get("queries") or {}
    connections = read_yaml(cfg["schedule_seed"]).get("connections") or {}
except (OSError, ValueError, yaml.YAMLError, AttributeError) as exc:
    done(2, f"cannot read the scheduler's files: {exc}")
repointed = {}
if cfg.get("state"):
    try:
        with open(os.path.join(cfg["state"], STATE_FILE), encoding="utf-8") as f:
            repointed = json.load(f).get("repointed") or {}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError) as exc:
        done(2, f"cannot read the scheduler's live state: {exc}")


def query_text(key):
    """The query's entry as text, and the file a builder or script names."""
    entry = queries.get(key)
    text = json.dumps(entry, ensure_ascii=False)
    items = entry if isinstance(entry, list) else [entry]
    for item in items:
        for word in ("builder", "script"):
            ref = item.get(word) if isinstance(item, dict) else None
            if isinstance(ref, str) and ":" in ref:
                try:
                    with open(os.path.join(cfg["repository"], ref.split(":", 1)[0]),
                              encoding="utf-8") as f:
                        text += "\n" + f.read()
                except OSError:
                    pass
    return text


def on_target(job):
    names = [job.get("connection")] if job.get("connection") else \
        list((job.get("connections") or {}).values())
    for name in names:
        conn = connections.get(name) if isinstance(connections, dict) else None
        target = str((conn or {}).get("target") or "")
        where = repointed.get(name) or target.split(":", 1)[0].split("/", 1)[0]
        if where == node:
            return True
    return False


missing = []
for item in wanted:
    runs = item["runs"]
    ran = False
    for job in jobs:
        if not isinstance(job, dict) or runs not in query_text(job.get("key")):
            continue
        if not on_target(job):
            continue
        try:
            if completed_runs(cfg["log"], str(job.get("name")), since):
                ran = True
                break
        except OSError as exc:
            done(2, f"cannot read the scheduler's log: {exc}")
    if not ran:
        missing.append(f"no job running {runs} from {socket.gethostname()} on {node}")
if missing:
    done(1, "; ".join(missing) + ".")
done(0, f"every listed job runs from this scheduler on {node} since {since} "
        f"({len(wanted)} job(s)).")
PY
