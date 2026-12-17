#!/bin/sh
# NS2 a run again writes no row twice (vet-noshow-calls; purpose 17, spec
# D904): a runs invariant, on the runs of feed-noshow since the judged moment,
# as office's runs record them.
#
# Runs on the runner node (the report runner, backoffice) as root, fed to `sh -s`
# by gmctl check, with CHECK_SINCE (YYYY-MM-DDTHH:MM:SSZ). It raises the judged
# moment to the runner's last reload (check-runs since) and reads the agenda
# (records/clinic) and office (records/office) as gm_check with check-sql (read
# only); it never runs a job. A table read with row security needs the GM's
# read policy (spec D432): gone, the check exits 2.
#
# - By their natural keys, whatever the constraints left: no booking twice in
#   noshow_bookings (booking_id), no list row twice (score_date, booking_id)
#   and no day's list from two runs in noshow_call_list (a run again
#   republishes it whole), no booking twice in a judged run's raw copy
#   (run_id, booking_id), no month and section twice in noshow_monthly.
# - Exit 1: a key held twice. Exit 0: at least one judged run that read a
#   booking (the strongest witness a day run twice), none held twice. Exit 3
#   otherwise, remaining= until the feeder's next run. Exit 2: it cannot judge.
#
# Written for the clinic's names (CLINIC and OFFICE below: the primary records,
# its databases clinic and office); the GM adapts them as it copies the
# purpose (gm.md, "Names to adapt").
exec /usr/bin/python3 -I - <<'PY'
INVARIANT = "NS2"
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

CHECK_SQL = "/usr/local/lib/gm/check-sql"
CHECK_RUNS = "/usr/local/lib/gm/check-runs"
JOBS_YAML = "/srv/scheduler/jobs/jobs.yaml"
QUERIES_YAML = "/srv/scheduler/repository/queries.yaml"
FMT = "%Y-%m-%dT%H:%M:%SZ"


def cannot(text):
    print(f"{INVARIANT} cannot be judged: {text}")
    sys.exit(2)


def helper(argv, stdin=None):
    try:
        p = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    except OSError as exc:
        cannot(f"{argv[0]}: {exc.strerror}")
    if p.returncode != 0:
        cannot(p.stderr.strip() or f"{argv[0]} exited {p.returncode}")
    return p.stdout


def epoch(text):
    return datetime.strptime(text, FMT).replace(tzinfo=timezone.utc).timestamp()


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime(FMT)


def runs(job, since):
    """(start, end, rows) of each successful run of `job` ended after `since`."""
    out = []
    for line in helper([CHECK_RUNS, "runs", job, iso(since)]).splitlines():
        start, end, rows, ms = line.split()
        end = epoch(end)
        out.append((epoch(start) if start != "-" else end - float(ms[3:]) / 1000, end,
                    int(rows[5:])))
    return out


def query(db, text, **values):
    """One statement on db (node, database) as gm_check, its one row's one
    column read as JSON."""
    argv = [CHECK_SQL, "-h", db[0], "-d", db[1]]
    for name, value in values.items():
        argv += ["-v", f"{name}={value}"]
    out = helper(argv, text).strip()
    try:
        return json.loads(out)
    except ValueError:
        cannot(f"{db[0]}/{db[1]}: an answer that is not JSON: {out[:80]!r}")


def rows(db, text, **values):
    """A statement's rows, each the list of its column values in order (as
    JSON gives them), read as gm_check in a read-only transaction."""
    argv = [CHECK_SQL, "-h", db[0], "-d", db[1]]
    for name, value in values.items():
        argv += ["-v", f"{name}={value}"]
    out = helper(argv, "SELECT coalesce(json_agg(x), '[]')::text FROM (\n" + text.strip().rstrip(";")
                 + "\n) x").strip()
    try:
        return json.loads(out, object_pairs_hook=lambda pairs: [v for _, v in pairs])
    except ValueError:
        cannot(f"{db[0]}/{db[1]}: an answer that is not JSON: {out[:80]!r}")


def too_soon(job, why):
    out = subprocess.run([CHECK_RUNS, "next", job], capture_output=True, text=True).stdout
    if "remaining=" not in out:
        cannot(f"{job} is not in the loaded jobs.yaml, or never due: no run to wait for")
    print(f"remaining={max(1, int(out.split('remaining=')[1].split()[0]))} {why}")
    sys.exit(3)


def present(problems, window):
    more = f" ({len(problems)} such {window})" if len(problems) > 1 else ""
    print(f"{INVARIANT} present: {problems[0]}{more}")
    sys.exit(1)


# The GM's read policy (spec D432): a table with row security is read only
# through gm_check_read; dropped, or a restrictive policy naming public or
# gm_check, every read would come back empty, so the check refuses to judge.
GUARD = """
SELECT coalesce(jsonb_agg(t ORDER BY t), '[]')::text FROM (
  SELECT c.oid::regclass::text AS t FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE c.oid = ANY (string_to_array(%(tables)s, ',')::regclass[]) AND c.relrowsecurity
     AND (NOT EXISTS (SELECT 1 FROM pg_policies p WHERE p.schemaname = n.nspname AND p.tablename = c.relname
                        AND p.policyname = 'gm_check_read')
          OR EXISTS (SELECT 1 FROM pg_policies p WHERE p.schemaname = n.nspname AND p.tablename = c.relname
                       AND p.permissive = 'RESTRICTIVE' AND p.roles && ARRAY['public', 'gm_check']::name[]))) x
"""


def guard(db, tables):
    gone = query(db, GUARD, tables=",".join(tables))
    if gone:
        cannot(f"the GM's read policy on {gone[0]} is gone ({db[0]}/{db[1]})")


def local_days(db, starts):
    """[(start, day's lo, day's hi, day)]: each run's yesterday, the
    customer's local date (business_settings.timezone) before its start, and
    that day's bounds (epoch seconds)."""
    if not starts:
        return []
    return [(float(s), float(lo), float(hi), d) for s, lo, hi, d in query(db, """
SELECT coalesce(jsonb_agg(jsonb_build_array(s, extract(epoch FROM (d::timestamp AT TIME ZONE b.timezone)),
                                            extract(epoch FROM ((d + 1)::timestamp AT TIME ZONE b.timezone)), d)
                          ORDER BY s), '[]')::text
  FROM business_settings b,
       LATERAL (SELECT s, (to_timestamp(s) AT TIME ZONE b.timezone)::date - 1 AS d
                  FROM unnest(string_to_array(%(starts)s, ',')::float8[]) AS s) x
""", starts=",".join(str(s) for s in starts))]


def runner_code(job, option):
    """The loaded job's queries.yaml entry and the SQL of the key its option
    names: the job's code as the runner runs it."""
    try:
        import yaml
        with open(JOBS_YAML, encoding="utf-8") as fh:
            jobs = {j.get("name"): j for j in (yaml.safe_load(fh) or {}).get("jobs") or []}
        with open(QUERIES_YAML, encoding="utf-8") as fh:
            queries = (yaml.safe_load(fh) or {}).get("queries") or {}
    except (OSError, ImportError, ValueError) as exc:
        cannot(f"the runner's files cannot be read: {exc}")
    if job not in jobs:
        cannot(f"{job} is not in the loaded jobs.yaml")
    entry = queries.get(jobs[job].get("key"))
    if not isinstance(entry, dict) or not isinstance(entry.get("options"), dict):
        cannot(f"{job}'s key {jobs[job].get('key')} is not a script with options in queries.yaml")
    sql = (queries.get(entry["options"].get(option)) or {}).get("sql")
    if not isinstance(sql, str):
        cannot(f"{job}'s {option} key {entry['options'].get(option)} has no SQL in queries.yaml")
    return entry, sql


try:
    since = epoch(os.environ.get("CHECK_SINCE", ""))
except ValueError:
    cannot(f"CHECK_SINCE {os.environ.get('CHECK_SINCE', '')!r} is not YYYY-MM-DDTHH:MM:SSZ")
judged = epoch(helper([CHECK_RUNS, "since", iso(since)]).strip())
window = f"since {iso(judged)}"


CLINIC = ("records", "clinic")       # the source part (the primary; the job reads its standby)
OFFICE = ("records", "office")       # the target part
PURPOSE, JOB = "vet-noshow-calls", "feed-noshow"
KINDS = "('consultation', 'imaging', 'surgery')"


def judged_runs():
    """[(run id, its extraction, its local day)] of each feed-noshow run office's runs record since
    the judged moment that read a booking, oldest first; the extraction as the database's text, the
    day the customer's local date of it (sched_settings.timezone)."""
    found = rows(OFFICE, """
SELECT r.id, max(w.extracted_at)::text FROM runs r JOIN noshow_raw_bookings w ON w.run_id = r.id
 WHERE r.purpose = %(purpose)s AND r.job = %(job)s AND r.started_at >= to_timestamp(%(judged)s::float8)
 GROUP BY r.id ORDER BY r.id""", purpose=PURPOSE, job=JOB, judged=judged)
    if not found:
        return []
    days = dict(rows(CLINIC, """
SELECT x.at, (x.at::timestamptz AT TIME ZONE s.timezone)::date::text
  FROM sched_settings s, unnest(string_to_array(%(ats)s, ',')) AS x (at) WHERE s.id = 1""",
                     ats=",".join(f[1] for f in found)))
    return [(int(run), at, days[at]) for run, at in found]

DUPLICATES = """
SELECT 'noshow_bookings', booking_id::text, count(*)::int FROM noshow_bookings GROUP BY booking_id HAVING count(*) > 1
UNION ALL
SELECT 'noshow_call_list', score_date || ' ' || booking_id, count(*)::int FROM noshow_call_list
 GROUP BY score_date, booking_id HAVING count(*) > 1
UNION ALL
SELECT 'noshow_call_list', score_date || ' from runs ' || string_agg(DISTINCT run_id::text, ', '), count(DISTINCT run_id)::int
  FROM noshow_call_list GROUP BY score_date HAVING count(DISTINCT run_id) > 1
UNION ALL
SELECT 'noshow_raw_bookings', run_id || ' ' || booking_id, count(*)::int FROM noshow_raw_bookings
 WHERE run_id = ANY (string_to_array(%(runs)s, ',')::bigint[]) GROUP BY run_id, booking_id HAVING count(*) > 1
UNION ALL
SELECT 'noshow_monthly', month || ' section ' || section_id, count(*)::int FROM noshow_monthly
 GROUP BY month, section_id HAVING count(*) > 1"""

guard(CLINIC, ["sched_settings"])
guard(OFFICE, ["runs", "noshow_raw_bookings", "noshow_bookings", "noshow_call_list", "noshow_monthly"])
found = judged_runs()
if not found:
    too_soon(JOB, f"no run of {JOB} {window} that read a booking")
problems = [f"{table}: {key} {n} times" for table, key, n in
            rows(OFFICE, DUPLICATES, runs=",".join(str(r[0]) for r in found))]
replays = len(found) - len({r[2] for r in found})
if problems:
    present(problems, window)
print(f"{INVARIANT} fixed: {len(found)} runs of {JOB} {window}"
      f"{f' ({replays} a day run again)' if replays else ''}, no booking, list row, raw row or month twice")
sys.exit(0)
PY
