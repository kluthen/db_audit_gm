#!/bin/sh
# NS3 the day's call list as the rule makes it (vet-noshow-calls; purpose 17,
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
# - Each local day D a judged run scored, its list (noshow_call_list, score
#   date D) from one run, judged at that run's extraction: at most ten rows,
#   ranked 1 to n, each starting on D + 2 in the customer's zone, and exactly
#   the rule's: the consultation, imaging and surgery bookings of D + 2 still
#   booked then (booked before it, not cancelled, arrived nor a no-show by
#   then), tier 1 booked more than 21 days before D, else tier 2 an animal
#   with a no-show marked by then over the 12 months before the booking's day,
#   by tier, start and booking id. A day with no list is judged against an
#   empty one at its last run, unless that run broke a blocking rule (R1 to
#   R3: the list not published).
# - Exit 1: a list off the rule, too long, mis-ranked, off its day or from two
#   runs. Exit 0: at least one day judged, none failing. Exit 3 otherwise,
#   remaining= until the feeder's next run. Exit 2: it cannot judge.
# - Known limit: as NS1's, a cancellation committed just after the run's
#   snapshot with its stamp before it.
#
# Written for the clinic's names (CLINIC and OFFICE below: the primary records,
# its databases clinic and office); the GM adapts them as it copies the
# purpose (gm.md, "Names to adapt").
exec /usr/bin/python3 -I - <<'PY'
INVARIANT = "NS3"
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

# The day's call list as the rule makes it from the agenda at the run's
# extraction %(t)s, the score date %(day)s: the bookings of the day after
# next still booked then, tier 1 booked more than 21 days before the score
# date, tier 2 an animal with a no-show over the 12 months before the
# booking's day (as marked then), by tier, start and booking id, ten at most.
EXPECTED = """
WITH s AS (SELECT timezone AS tz, no_show_minutes * interval '1 minute' AS nsm FROM sched_settings WHERE id = 1),
c AS (
  SELECT b.id, b.starts_at,
         CASE WHEN %(day)s::date - (b.booked_at AT TIME ZONE s.tz)::date > 21 THEN 1
              WHEN EXISTS (SELECT 1 FROM sched_bookings p
                            WHERE p.animal_id = b.animal_id AND p.kind IN """ + KINDS + """
                              AND p.state = 'no-show' AND p.starts_at + s.nsm <= %(t)s::timestamptz
                              AND (p.starts_at AT TIME ZONE s.tz)::date
                                  >= ((b.starts_at AT TIME ZONE s.tz)::date - interval '12 months')::date
                              AND (p.starts_at AT TIME ZONE s.tz)::date < (b.starts_at AT TIME ZONE s.tz)::date)
              THEN 2 END AS tier
    FROM s CROSS JOIN sched_bookings b
   WHERE b.kind IN """ + KINDS + """ AND (b.starts_at AT TIME ZONE s.tz)::date = %(day)s::date + 2
     AND b.booked_at <= %(t)s::timestamptz
     AND NOT coalesce(b.cancelled_at <= %(t)s::timestamptz, false)
     AND NOT (b.state = 'arrived' AND b.arrived_at <= %(t)s::timestamptz)
     AND NOT (b.state = 'no-show' AND b.starts_at + s.nsm <= %(t)s::timestamptz))
SELECT id, tier, (starts_at AT TIME ZONE (SELECT tz FROM s))::date::text FROM c WHERE tier IS NOT NULL
 ORDER BY tier, starts_at, id LIMIT 10"""
from datetime import timedelta

LOCAL = """
SELECT x.id, (x.at::timestamptz AT TIME ZONE s.timezone)::date::text
  FROM sched_settings s, unnest(string_to_array(%(ids)s, ',')::integer[], string_to_array(%(ats)s, ',')) AS x (id, at)
 WHERE s.id = 1"""

guard(CLINIC, ["sched_settings", "sched_bookings"])
guard(OFFICE, ["runs", "noshow_raw_bookings", "noshow_call_list", "noshow_rule_breaches"])
found = judged_runs()
problems, judged_days = [], 0
for day in sorted({r[2] for r in found}):
    listed = rows(OFFICE, """
SELECT l.booking_id, l.rank, l.tier, l.starts_at::text, l.run_id,
       (SELECT max(w.extracted_at)::text FROM noshow_raw_bookings w WHERE w.run_id = l.run_id)
  FROM noshow_call_list l WHERE l.score_date = %(day)s::date ORDER BY l.rank, l.booking_id""", day=day)
    runs_of_day = [r for r in found if r[2] == day]
    if listed:
        if len({r[4] for r in listed}) != 1:
            problems.append(f"{day}: the list from {len({r[4] for r in listed})} runs")
            continue
        at = listed[0][5]
    else:
        last = runs_of_day[-1]
        if query(OFFICE, "SELECT EXISTS (SELECT 1 FROM noshow_rule_breaches WHERE blocking AND run_id = %(run)s::bigint)"
                         "::text", run=last[0]) is True:
            continue
        at = last[1]
    judged_days += 1
    expected = rows(CLINIC, EXPECTED, t=at, day=day)
    target = (datetime.strptime(day, "%Y-%m-%d").date() + timedelta(days=2)).isoformat()
    if len(listed) > 10:
        problems.append(f"{day}: {len(listed)} bookings listed, ten at most")
    if [r[1] for r in listed] != list(range(1, len(listed) + 1)):
        problems.append(f"{day}: the ranks {[r[1] for r in listed]}, not 1 to {len(listed)}")
    if listed:
        local = dict(rows(CLINIC, LOCAL, ids=",".join(str(r[0]) for r in listed),
                          ats=",".join(r[3] for r in listed)))
        off = [r[0] for r in listed if local.get(r[0]) != target]
        if off:
            problems.append(f"{day}: booking {off[0]} listed, not starting on {target} (local)")
    if [(r[0], r[2]) for r in listed] != [(e[0], e[1]) for e in expected]:
        problems.append(f"{day}: listed {[(r[0], r[2]) for r in listed]} (booking, tier), the rule gives "
                        f"{[(e[0], e[1]) for e in expected]}")
if problems:
    present(problems, window)
if judged_days:
    print(f"{INVARIANT} fixed: {len(found)} runs of {JOB} {window}, the call lists of {judged_days} days as the "
          "rule gives them, ten at most, the day after next")
    sys.exit(0)
too_soon(JOB, f"{len(found)} runs of {JOB} {window}, no list to judge")
PY
