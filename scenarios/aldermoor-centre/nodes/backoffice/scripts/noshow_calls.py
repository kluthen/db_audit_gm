# from scenario: compose/backoffice/scripts/noshow_calls.py
"""The no-show call list (purpose 17, vet-noshow-calls; spec D904): the back
office's report runner's two jobs.

Called by the scheduler as <function>(conns, options, log): `conns["sched"]`
the agenda on its standby as noshow_reports, read only, `conns["office"]` the
back office's database as office_jobs (psycopg 3, autocommit off).

- feed (feed-noshow, 06:00), the feeder. On the standby, in one repeatable-
  read transaction: the customer's local date and zone and the no-show delay
  (options["settings"]), its first statement, whose clock is the extraction's
  moment; then the consultations, imaging and surgery bookings to read
  (options["read"]): booked or cancelled since the mark (ten minutes'
  overlap), every booking office holds as still booked whose start has
  passed (a change to arrived or no-show has no stamp of its own), and every
  booking of the day after next, with the animal's first visit and its
  no-shows in the 12 months before the booking's local day. Then one
  transaction in office: the runs row, the raw copy (appended), the
  bookings upserted from it (options["upsert"], on booking_id), the rules
  R1 to R3 (options["rules"], blocking) and R4 (options["volume"], a
  warning), each one broken a noshow_rule_breaches row; with none blocking,
  the day's call list (options["list"]), upserted on (score_date,
  booking_id), the rows no longer listed removed; the retention's purge
  (options["purge"]); the mark; the runs row's counts and end, last.
- close (close-noshow-month, 06:30): run daily, it acts on the 1st only, in
  the customer's local time (spec D436); on any other date it writes neither
  output nor runs row. The past month per section computed in office from
  the bookings and the call lists (options["compute"]), written once.

The SQL keys are read from the runner's queries.yaml at each run, so the
queries there are the jobs' code. Logs counts and dates only, never an id of
an animal. Returns the rows written (the runs row included). Imports the
standard library and PyYAML only.
"""

import datetime
from pathlib import Path

import yaml

PURPOSE = "vet-noshow-calls"
QUERIES = Path(__file__).resolve().parent.parent / "queries.yaml"
MARK = "feed"
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
VOLUME_MIN_RUNS, VOLUME_LOW, VOLUME_HIGH = 7, 0.5, 1.5    # R4, against the last 28 runs' median (volume)


def _sql(options, name):
    with open(QUERIES, encoding="utf-8") as fh:
        return yaml.safe_load(fh)["queries"][options[name]]["sql"]


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _settings(sched, options):
    """(today, zone, no-show minutes, the extraction's moment): the first
    statement of the standby's repeatable-read transaction, its snapshot."""
    with sched.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        cur.execute(_sql(options, "settings"))
        return cur.fetchone()


def _run_row(cur, job, started):
    cur.execute("INSERT INTO runs (purpose, job, started_at) VALUES (%s, %s, %s) RETURNING id",
                (PURPOSE, job, started))
    return cur.fetchone()[0]


def _close_run_row(cur, run_id, read, written):
    cur.execute("UPDATE runs SET rows_read = %s, rows_written = %s, finished_at = now() WHERE id = %s",
                (read, written, run_id))


def feed(conns, options, log):
    sched, office = conns["sched"], conns["office"]
    started = _now()
    with office.cursor() as cur:
        cur.execute("SELECT booked_at, at FROM noshow_watermarks WHERE name = %s", (MARK,))
        mark = cur.fetchone() or (EPOCH, EPOCH)
        cur.execute("SELECT coalesce(array_agg(booking_id ORDER BY booking_id), '{}') FROM noshow_bookings"
                    " WHERE state = 'booked' AND starts_at <= now()")
        pending = cur.fetchone()[0]
    office.commit()

    today, tz, nsm, extracted = _settings(sched, options)
    day2 = today + datetime.timedelta(days=2)
    with sched.cursor() as cur:
        cur.execute("SELECT %s::date::timestamp AT TIME ZONE %s, (%s::date + 1)::timestamp AT TIME ZONE %s",
                    (day2, tz, day2, tz))
        lo, hi = cur.fetchone()
        cur.execute(_sql(options, "read"), {"booked_mark": mark[0], "at_mark": mark[1], "pending": pending,
                                            "lo": lo, "hi": hi, "tz": tz})
        read = cur.fetchall()
    sched.commit()

    with office.cursor() as cur:
        run_id = _run_row(cur, "feed-noshow", started)
        cur.executemany("INSERT INTO noshow_raw_bookings (run_id, extracted_at, booking_id, type_id, kind, section_id,"
                        " animal_id, starts_at, ends_at, state, source, booked_at, cancelled_at, cancel_reason)"
                        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        [(run_id, extracted, *r[:12]) for r in read])
        cur.execute(_sql(options, "upsert"), {"run": run_id, "tz": tz, "ids": [r[0] for r in read],
                                              "first": [r[12] for r in read], "noshows": [r[13] for r in read]})
        upserted = cur.rowcount

        cur.execute(_sql(options, "rules"), {"run": run_id, "nsm": nsm})
        breaches = [(rule, True, n, ids) for rule, n, ids in cur.fetchall() if n]
        cur.execute(_sql(options, "volume"), {"run": run_id})
        median, runs = cur.fetchone()
        if runs >= VOLUME_MIN_RUNS and median and not VOLUME_LOW * median <= len(read) <= VOLUME_HIGH * median:
            breaches.append(("R4", False, len(read), []))
        cur.executemany("INSERT INTO noshow_rule_breaches (run_id, rule, blocking, rows, booking_ids)"
                        " VALUES (%s, %s, %s, %s, %s)", [(run_id, *b) for b in breaches])
        blocked = [b[0] for b in breaches if b[1]]

        listed, removed = [], 0
        if not blocked:
            cur.execute(_sql(options, "list"), {"day": today})
            listed = cur.fetchall()
            cur.executemany("INSERT INTO noshow_call_list (score_date, booking_id, rank, tier, starts_at, section_id,"
                            " type_id, booked_at, animal_noshows_12m, extracted_at, run_id)"
                            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                            " ON CONFLICT (score_date, booking_id) DO UPDATE SET rank = EXCLUDED.rank,"
                            " tier = EXCLUDED.tier, starts_at = EXCLUDED.starts_at, section_id = EXCLUDED.section_id,"
                            " type_id = EXCLUDED.type_id, booked_at = EXCLUDED.booked_at,"
                            " animal_noshows_12m = EXCLUDED.animal_noshows_12m,"
                            " extracted_at = EXCLUDED.extracted_at, run_id = EXCLUDED.run_id",
                            [(today, *r, run_id) for r in listed])
            cur.execute("DELETE FROM noshow_call_list WHERE score_date = %s AND booking_id <> ALL (%s)",
                        (today, [r[0] for r in listed]))
            removed = cur.rowcount

        cur.execute(_sql(options, "purge"), {"day": today, "at": extracted})
        purged = cur.fetchone()
        if read:
            newest = max(r[9] for r in read)
            mark = (max(mark[0], newest), extracted)
        else:
            mark = (mark[0], extracted)
        cur.execute("INSERT INTO noshow_watermarks (name, booked_at, at, run_id) VALUES (%s, %s, %s, %s)"
                    " ON CONFLICT (name) DO UPDATE SET booked_at = EXCLUDED.booked_at, at = EXCLUDED.at,"
                    " run_id = EXCLUDED.run_id", (MARK, *mark, run_id))
        written = len(read) + upserted + len(breaches) + len(listed)
        _close_run_row(cur, run_id, len(read), written)
    office.commit()
    log(f"day={today} read={len(read)} pending={len(pending)} upserted={upserted}"
        f" breaches={','.join(b[0] for b in breaches) or 'none'}"
        f" list={'not published (' + ','.join(blocked) + ')' if blocked else len(listed)}"
        f"{f' removed={removed}' if removed else ''}"
        f" purged=raw:{purged[0]},bookings:{purged[1]},lists:{purged[2]},months:{purged[3]}")
    return 1 + written


def close(conns, options, log):
    sched, office = conns["sched"], conns["office"]
    started = _now()
    today, _, _, _ = _settings(sched, options)
    sched.commit()
    if today.day != 1:
        log(f"today={today}: not the 1st, nothing done")
        return 0
    month = (today - datetime.timedelta(days=1)).replace(day=1)
    with office.cursor() as cur:
        cur.execute(_sql(options, "compute"), {"month": month})
        rows = cur.fetchall()
        cur.execute("SELECT EXISTS (SELECT 1 FROM noshow_monthly WHERE month = %s)", (month,))
        held = cur.fetchone()[0]
        todo = [] if held else rows
        run_id = _run_row(cur, "close-noshow-month", started)
        cur.executemany("INSERT INTO noshow_monthly (month, section_id, bookings, no_shows, no_show_rate,"
                        " listed_no_shows, listed_share, run_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                        [(month, *r, run_id) for r in todo])
        _close_run_row(cur, run_id, len(rows), len(todo))
    office.commit()
    log(f"month={month} sections={len(rows)} written={len(todo)}{' (already held)' if held else ''}")
    return 1 + len(todo)
