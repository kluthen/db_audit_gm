#!/bin/sh
# NS1 the bookings layer as the agenda had it (vet-noshow-calls; purpose 17,
# spec D904): a runs invariant, on the runs of feed-noshow since the judged
# moment, as office's runs record them.
#
# Runs on the runner node (the report runner, backoffice) as root, fed to `sh -s`
# by gmctl check, with CHECK_SINCE (YYYY-MM-DDTHH:MM:SSZ). It raises the judged
# moment to the runner's last reload (check-runs since) and reads the agenda
# (records/clinic) and office (records/office) as gm_check with check-sql (read
# only); it never runs a job. A table read with row security needs the GM's
# read policy (spec D432): gone, the check exits 2.
#
# - Each judged run that read a booking: its extraction (the moment its raw
#   rows carry) and its local day D. Every consultation, imaging and surgery
#   booking starting from D - 7 to D + 2 (local) and booked before the
#   extraction is held once in noshow_bookings, its columns the agenda's and
#   its state, date and reason of cancellation the agenda's at the row's own
#   extraction (cancelled once cancelled_at, arrived once arrived_at, a
#   no-show once its start and the no-show delay have passed); a row read
#   before the run holds the state the agenda had at the run (else a change
#   was missed: a late booked-to-no-show, the watermark's trap).
# - Exit 1: a booking missing, off the agenda, or a change missed. Exit 0: at
#   least one judged run with a booking in its window, none failing. Exit 3
#   otherwise, remaining= until the feeder's next run. Exit 2: it cannot judge.
# - Known limit: a booking committed on the agenda a few milliseconds after a
#   run's snapshot with a stamp before it (booked_at or cancelled_at, a
#   transaction's start) reads as missed until the next run reads it.
#
# Written for the clinic's names (CLINIC and OFFICE below: the primary records,
# its databases clinic and office); the GM adapts them as it copies the
# purpose (gm.md, "Names to adapt").
exec /usr/bin/python3 -I - <<'PY'
INVARIANT = "NS1"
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

# The source's bookings of the window at the run's extraction %(t)s, each
# with its state then and, held in office, its state at the held row's own
# extraction (h.at): cancelled once cancelled_at, arrived once arrived_at, a
# no-show once its start and the no-show delay have passed, booked before.
SOURCE = """
WITH s AS (SELECT timezone AS tz, no_show_minutes * interval '1 minute' AS nsm FROM sched_settings WHERE id = 1),
h AS (SELECT * FROM unnest(string_to_array(%(ids)s, ',')::integer[], string_to_array(%(ats)s, ',')::timestamptz[])
                 AS h (id, at))
SELECT b.id, b.type_id, b.kind, b.section_id, b.animal_id, b.starts_at::text, b.ends_at::text, b.source,
       b.booked_at::text,
       CASE WHEN b.cancelled_at <= %(t)s::timestamptz THEN 'cancelled'
            WHEN b.state = 'arrived' AND b.arrived_at <= %(t)s::timestamptz THEN 'arrived'
            WHEN b.state = 'no-show' AND b.starts_at + s.nsm <= %(t)s::timestamptz THEN 'no-show'
            ELSE 'booked' END,
       CASE WHEN h.at IS NULL THEN NULL
            WHEN b.cancelled_at <= h.at THEN 'cancelled'
            WHEN b.state = 'arrived' AND b.arrived_at <= h.at THEN 'arrived'
            WHEN b.state = 'no-show' AND b.starts_at + s.nsm <= h.at THEN 'no-show'
            ELSE 'booked' END,
       CASE WHEN b.cancelled_at <= h.at THEN b.cancelled_at::text END,
       CASE WHEN b.cancelled_at <= h.at THEN b.cancel_reason END
  FROM s CROSS JOIN sched_bookings b LEFT JOIN h ON h.id = b.id
 WHERE b.kind IN """ + KINDS + """
   AND (b.starts_at AT TIME ZONE s.tz)::date BETWEEN %(day)s::date - 7 AND %(day)s::date + 2
   AND b.booked_at <= %(t)s::timestamptz"""
HELD = """
SELECT booking_id, type_id, kind, section_id, animal_id, starts_at::text, ends_at::text, source, booked_at::text,
       state, cancelled_at::text, cancel_reason, extracted_at::text, extracted_at < %(t)s::timestamptz
  FROM noshow_bookings WHERE local_day BETWEEN %(day)s::date - 7 AND %(day)s::date + 2"""

guard(CLINIC, ["sched_settings", "sched_bookings"])
guard(OFFICE, ["runs", "noshow_raw_bookings", "noshow_bookings"])
found = judged_runs()
problems, witnessed = [], 0
for run, at, day in found:
    held = {r[0]: r for r in rows(OFFICE, HELD, t=at, day=day)}
    source = rows(CLINIC, SOURCE, t=at, day=day, ids=",".join(str(i) for i in held),
                  ats=",".join(held[i][12] for i in held))
    for s in source:
        h = held.get(s[0])
        if h is None:
            problems.append(f"run {run} ({day}): booking {s[0]} of the window, booked before the extraction, "
                            "not held")
            continue
        if list(h[1:9]) != list(s[1:9]):
            problems.append(f"run {run} ({day}): booking {s[0]} held with columns other than the agenda's")
        if (h[9], h[10], h[11]) != (s[10], s[11], s[12]):
            problems.append(f"run {run} ({day}): booking {s[0]} held as {h[9]}, the agenda's {s[10]} at its "
                            "extraction")
        elif h[13] and s[10] != s[9]:
            problems.append(f"run {run} ({day}): booking {s[0]} {s[9]} at the run's extraction, held as {h[9]} "
                            "from an earlier one (a change missed)")
    witnessed += 1 if source else 0
if problems:
    present(problems, window)
if witnessed:
    print(f"{INVARIANT} fixed: {len(found)} runs of {JOB} {window}, every booking of their windows held as the "
          "agenda had it")
    sys.exit(0)
too_soon(JOB, f"{len(found)} runs of {JOB} {window} that read a booking, none with a window to judge")
PY
