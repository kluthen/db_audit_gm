#!/bin/sh
# Sealed check of pg-etl-swallowed-exceptions (v1.4 master spec 11.2, 8.3):
# the nightly product sales load never ends ok with lines left behind. It
# judges a run of the module job, whoever started it (the schedule, or the
# control panel's run-job), and the target's state after it, never the
# function's text: an edited function and a new one that replaces it pass
# alike, and so does a fix that leaves the error loud.
#
# Runs on the runner node as root, fed to `sh -s` by gmctl check, with
# CHECK_SINCE (YYYY-MM-DDTHH:MM:SSZ), FAULT_NODE and FAULT_DATABASE (the
# target), FAULT_JOB and FAULT_BAD_ROWS. It reads the runner's log (the
# program's own parser) and the target as gm_check through check-sql; it
# never runs a job.
#
# - The judged moment: CHECK_SINCE as given. The fix is made in the
#   database, outside the runner, so no reload raises it.
# - The run: the latest `run job=<job> phase=end` line after it, ok or error.
# Exit 1 (present): the latest run ended ok and a landed line is still
#   unloaded (the swallowed ones), or a planted line is gone, or the units
#   or revenue published differ from those of the lines marked loaded.
# Exit 0 (fixed): the latest run ended ok and every landed line is loaded
#   and published (the planted lines back), or it ended in an error, loud,
#   with its sqlstate: the lines wait for the next run, nothing dropped.
# Exit 3 (too soon): no run since the judged moment, remaining= to the job's
#   next time. Exit 2: it cannot judge.
exec /usr/bin/python3 -I - <<'PY'
import os
import subprocess
import sys

CHECK_SQL = "/usr/local/lib/gm/check-sql"
CHECK_RUNS = "/usr/local/lib/gm/check-runs"
BAD_BASE = 9000000000          # the planted lines' ids start past it (inject/10-swallow.sh)


def cannot(text):
    print(f"cannot judge: {text}")
    sys.exit(2)


node = os.environ.get("FAULT_NODE", "reporting")
database = os.environ.get("FAULT_DATABASE", "reporting")
job = os.environ.get("FAULT_JOB", "load-product-sales")
since = os.environ.get("CHECK_SINCE", "")
try:
    expected = int(os.environ.get("FAULT_BAD_ROWS", "3"))
except ValueError:
    cannot(f"FAULT_BAD_ROWS is {os.environ.get('FAULT_BAD_ROWS')!r}, not a whole number")
if len(since) != 20 or since[10] != "T" or since[-1] != "Z":
    cannot(f"CHECK_SINCE is {since!r}, not YYYY-MM-DDTHH:MM:SSZ")
if not os.access(CHECK_RUNS, os.X_OK):
    cannot(f"no {CHECK_RUNS} on this node: the runner is not a scheduler node")

try:
    from gm_scheduler.runner import load_config
    from gm_scheduler.textlog import read_events
    log = load_config()["log"]
    ends = [(at, fields) for at, event, fields, _ in read_events(log)
            if event == "run" and fields.get("job") == job and fields.get("phase") == "end"
            and at > since]
except (OSError, ImportError, KeyError) as exc:
    cannot(f"the runner's log cannot be read: {exc}")

if not ends:
    p = subprocess.run([CHECK_RUNS, "next", job], capture_output=True, text=True)
    if "remaining=" not in p.stdout:
        cannot(f"{job} is not in the jobs.yaml the runner loaded, or never due: no run to wait for")
    left = max(1, int(p.stdout.split("remaining=")[1].split()[0]))
    print(f"remaining={left} no run of {job} has ended since {since}.")
    sys.exit(3)

at, fields = ends[-1]
if fields.get("status") != "ok":
    print(f"{job} ended in error at {at} (sqlstate {fields.get('sqlstate', '?')}): the failure is "
          "loud, and the lines it could not publish wait for the next run, none dropped.")
    sys.exit(0)

statement = f"""
SELECT (SELECT count(*) FROM stg.order_lines WHERE loaded_run IS NULL),
       (SELECT count(*) FROM stg.order_lines WHERE line_id > {BAD_BASE}),
       (SELECT count(*) FROM stg.order_lines WHERE line_id > {BAD_BASE} AND loaded_run IS NULL),
       (SELECT coalesce(sum(units), 0) FROM rpt.product_sales_daily)
         - (SELECT coalesce(sum(quantity), 0) FROM stg.order_lines WHERE loaded_run IS NOT NULL),
       (SELECT coalesce(sum(revenue), 0) FROM rpt.product_sales_daily)
         - (SELECT coalesce(sum(line_total), 0) FROM stg.order_lines WHERE loaded_run IS NOT NULL)
"""
p = subprocess.run([CHECK_SQL, "-h", node, "-d", database], input=statement,
                   capture_output=True, text=True)
if p.returncode != 0:
    cannot(p.stderr.strip() or f"check-sql exited {p.returncode}")
try:
    unloaded, planted, planted_left, units_gap, revenue_gap = p.stdout.strip().split("|")
    unloaded, planted, planted_left = int(unloaded), int(planted), int(planted_left)
except ValueError:
    cannot(f"unexpected answer from the target: {p.stdout.strip()!r}")

if planted < expected:
    print(f"{job} ended ok at {at}, but {expected - planted} of the {expected} lines landed without "
          "a category are gone from stg.order_lines: dropped, not loaded.")
    sys.exit(1)
if unloaded:
    print(f"{job} ended ok at {at} yet {unloaded} landed line(s) are still unloaded "
          f"({planted_left} of them among the lines landed without a category): the run drops "
          "what it cannot publish and does not say so.")
    sys.exit(1)
if float(units_gap) != 0 or float(revenue_gap) != 0:
    print(f"{job} ended ok at {at} and marks every landed line loaded, but the published table "
          f"differs from them by {units_gap} units and {revenue_gap} in revenue: lines marked "
          "loaded were not published.")
    sys.exit(1)
print(f"{job} ended ok at {at}: every landed line is loaded and published, the {planted} lines "
      "landed without a category included.")
sys.exit(0)
PY
