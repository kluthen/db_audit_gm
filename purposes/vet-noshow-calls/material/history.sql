-- history.sql of vet-noshow-calls (purpose 17, spec D904): the no-show call
-- list's past, planted in office before T0 as the jobs would have written
-- it. load-data runs it in the target (office) after the domains' loads, as
-- postgres, unseen, reading the agenda (vet-scheduling's bookings and
-- settings) through gm_src_source (postgres_fdw as gm_check; never the
-- standby), with load_epoch.
--
-- A booking's state at a moment T is replayed from the agenda: cancelled
-- once cancelled_at <= T, arrived once arrived_at <= T, a no-show once its
-- start and the no-show delay are <= T (the practice software marks it
-- then), booked before. The feed's runs are the 90 days whose 06:00 (local)
-- is before load_epoch; each reads what the job would have read: on the
-- first, every booking of the week before on (its initial load); then the
-- bookings booked or cancelled since the run before (ten minutes'
-- overlap), those booked at the run before whose start has now passed, and
-- the day after next's. The raw copy holds every run's rows, the bookings
-- each one's last read, the call lists the 90 days; the months the 12 before
-- load_epoch's whose 1st's 06:30 close is before load_epoch (the agenda's
-- history starts about a year before T0: the first month is partial), from
-- the same replay over every day of the year, its call lists included. The
-- same computations as the jobs' queries (material/runner/queries.yaml),
-- over the source's foreign tables.
CREATE TEMP TABLE h_settings AS
SELECT s.timezone AS tz, s.no_show_minutes * interval '1 minute' AS nsm, :'load_epoch'::timestamptz AS epoch
  FROM gm_src_source.sched_settings s WHERE s.id = 1;

CREATE TEMP TABLE h_b AS
SELECT b.id, b.type_id, b.kind, b.section_id, b.animal_id, b.starts_at, b.ends_at, b.state, b.source, b.booked_at,
       b.arrived_at, b.cancelled_at, b.cancel_reason, (b.starts_at AT TIME ZONE s.tz)::date AS local_day,
       (b.booked_at AT TIME ZONE s.tz)::date AS booked_day
  FROM h_settings s, gm_src_source.sched_bookings b
 WHERE b.kind IN ('consultation', 'imaging', 'surgery') AND b.booked_at < s.epoch;
CREATE INDEX ON h_b (animal_id, starts_at);
CREATE INDEX ON h_b (local_day);
ANALYZE h_b;

-- Every feed day of the replay (from two days before the first month
-- planted), its run's moment (06:00 local) and the run before's.
CREATE TEMP TABLE h_days AS
SELECT d, t, lag(t) OVER (ORDER BY d) AS tp
  FROM (SELECT g::date AS d, (g::date + time '06:00') AT TIME ZONE s.tz AS t
          FROM h_settings s,
               generate_series(((date_trunc('month', s.epoch AT TIME ZONE s.tz) - interval '12 months')::date - 2),
                               (s.epoch AT TIME ZONE s.tz)::date, interval '1 day') g) x, h_settings s
 WHERE t < s.epoch;
CREATE TEMP TABLE h_feeds AS
SELECT d, t, tp, t + interval '1 second' AS extracted_at, row_number() OVER (ORDER BY d) AS n
  FROM h_days WHERE d > (SELECT max(d) FROM h_days) - 90;

-- What each planted run read, each booking with its state at the
-- extraction.
CREATE TEMP TABLE h_read AS
SELECT f.d, f.extracted_at, b.id, b.type_id, b.kind, b.section_id, b.animal_id, b.starts_at, b.ends_at,
       CASE WHEN b.cancelled_at <= f.extracted_at THEN 'cancelled'
            WHEN b.state = 'arrived' AND b.arrived_at <= f.extracted_at THEN 'arrived'
            WHEN b.state = 'no-show' AND b.starts_at + s.nsm <= f.extracted_at THEN 'no-show'
            ELSE 'booked' END AS state,
       b.source, b.booked_at,
       CASE WHEN b.cancelled_at <= f.extracted_at THEN b.cancelled_at END AS cancelled_at,
       CASE WHEN b.cancelled_at <= f.extracted_at THEN b.cancel_reason END AS cancel_reason,
       b.local_day
  FROM h_feeds f CROSS JOIN h_settings s
  JOIN h_b b ON b.booked_at <= f.extracted_at
 WHERE (f.n = 1 AND b.local_day >= f.d - 7)
    OR (f.n > 1 AND (b.booked_at > f.tp - interval '10 minutes'
                     OR b.cancelled_at > f.tp - interval '10 minutes'
                     OR (b.starts_at <= f.t AND b.booked_at <= f.tp
                         AND NOT coalesce(b.cancelled_at <= f.tp, false)
                         AND NOT (b.state = 'arrived' AND b.arrived_at <= f.tp)
                         AND NOT (b.state = 'no-show' AND b.starts_at + s.nsm <= f.tp))))
    OR b.local_day = f.d + 2;

-- The animal figures of each read row, as the agenda held them then.
CREATE TEMP TABLE h_feat AS
SELECT r.d, r.id,
       CASE WHEN r.animal_id IS NOT NULL THEN NOT EXISTS (
         SELECT 1 FROM h_b p WHERE p.animal_id = r.animal_id AND p.state = 'arrived'
            AND p.arrived_at <= r.extracted_at AND p.starts_at < r.starts_at) END AS first_visit,
       (SELECT count(*) FROM h_b p CROSS JOIN h_settings s
         WHERE p.animal_id = r.animal_id AND p.state = 'no-show' AND p.starts_at + s.nsm <= r.extracted_at
           AND p.local_day >= (r.local_day - interval '12 months')::date AND p.local_day < r.local_day)::int
         AS noshows
  FROM h_read r;

CREATE TEMP TABLE h_runs AS
WITH r AS (
  INSERT INTO runs (purpose, job, started_at, finished_at, rows_read, rows_written)
  SELECT 'vet-noshow-calls', 'feed-noshow', f.t, f.t + interval '3 seconds', 0, 0
    FROM h_feeds f ORDER BY f.d
  RETURNING id, started_at)
SELECT f.d, r.id FROM r JOIN h_feeds f ON f.t = r.started_at;

INSERT INTO noshow_raw_bookings (run_id, extracted_at, booking_id, type_id, kind, section_id, animal_id, starts_at,
                                 ends_at, state, source, booked_at, cancelled_at, cancel_reason)
SELECT h.id, r.extracted_at, r.id, r.type_id, r.kind, r.section_id, r.animal_id, r.starts_at, r.ends_at, r.state,
       r.source, r.booked_at, r.cancelled_at, r.cancel_reason
  FROM h_read r JOIN h_runs h USING (d)
 ORDER BY r.d, r.id;

-- Each booking's last read, typed (noshow.feed.upsert), within the 90 days
-- the last run keeps.
INSERT INTO noshow_bookings (booking_id, type_id, kind, section_id, animal_id, starts_at, ends_at, state, source,
                             booked_at, cancelled_at, cancel_reason, local_day, local_weekday, local_hour, lead_days,
                             first_visit, animal_noshows_12m, extracted_at, run_id)
SELECT DISTINCT ON (r.id) r.id, r.type_id, r.kind, r.section_id, r.animal_id, r.starts_at, r.ends_at, r.state,
       r.source, r.booked_at, r.cancelled_at, r.cancel_reason, r.local_day,
       extract(isodow FROM r.starts_at AT TIME ZONE s.tz)::smallint,
       extract(hour FROM r.starts_at AT TIME ZONE s.tz)::smallint,
       r.local_day - (r.booked_at AT TIME ZONE s.tz)::date, x.first_visit, x.noshows, r.extracted_at, h.id
  FROM h_read r JOIN h_feat x USING (d, id) JOIN h_runs h USING (d) CROSS JOIN h_settings s
 WHERE r.local_day >= (SELECT max(d) FROM h_feeds) - 90
 ORDER BY r.id, r.d DESC;

-- The call lists of every day of the replay (noshow.feed.list): the day
-- after next's bookings still booked at the run, tiered and ranked.
CREATE TEMP TABLE h_lists AS
SELECT *
  FROM (SELECT c.*, row_number() OVER (PARTITION BY c.d ORDER BY c.tier, c.starts_at, c.id) AS rank
          FROM (SELECT y.d, y.t + interval '1 second' AS extracted_at, b.id, b.starts_at, b.section_id, b.type_id,
                       b.booked_at, n.noshows,
                       CASE WHEN y.d - b.booked_day > 21 THEN 1 WHEN n.noshows > 0 THEN 2 END AS tier
                  FROM h_days y CROSS JOIN h_settings s
                  JOIN h_b b ON b.local_day = y.d + 2 AND b.booked_at <= y.t + interval '1 second'
                  CROSS JOIN LATERAL (
                    SELECT count(*)::int AS noshows FROM h_b p
                     WHERE p.animal_id = b.animal_id AND p.state = 'no-show'
                       AND p.starts_at + s.nsm <= y.t + interval '1 second'
                       AND p.local_day >= (b.local_day - interval '12 months')::date
                       AND p.local_day < b.local_day) n
                 WHERE NOT coalesce(b.cancelled_at <= y.t + interval '1 second', false)
                   AND NOT (b.state = 'arrived' AND b.arrived_at <= y.t + interval '1 second')
                   AND NOT (b.state = 'no-show' AND b.starts_at + s.nsm <= y.t + interval '1 second')) c
         WHERE c.tier IS NOT NULL) z
 WHERE rank <= 10;

INSERT INTO noshow_call_list (score_date, booking_id, rank, tier, starts_at, section_id, type_id, booked_at,
                              animal_noshows_12m, extracted_at, run_id)
SELECT l.d, l.id, l.rank, l.tier, l.starts_at, l.section_id, l.type_id, l.booked_at, l.noshows, l.extracted_at, h.id
  FROM h_lists l JOIN h_runs h USING (d)
 ORDER BY l.d, l.rank;

-- The feed runs' counts: rows read; written the raw rows, the bookings
-- upserted (each read row, newer than the one held) and the list.
UPDATE runs u SET rows_read = c.n, rows_written = 2 * c.n + c.l
  FROM (SELECT h.id, (SELECT count(*) FROM h_read r WHERE r.d = h.d)::int AS n,
               (SELECT count(*) FROM h_lists l WHERE l.d = h.d)::int AS l
          FROM h_runs h) c
 WHERE u.id = c.id;

INSERT INTO noshow_watermarks (name, booked_at, at, run_id)
SELECT 'feed', (SELECT max(r.booked_at) FROM h_read r), f.extracted_at, h.id
  FROM h_feeds f JOIN h_runs h USING (d)
 WHERE f.d = (SELECT max(d) FROM h_feeds);

-- The months' closes (06:30 on the 1st, after its feed): each section's
-- month as the bookings stood at the 1st's feed (noshow.close.compute), the
-- no-shows listed from the replayed lists.
CREATE TEMP TABLE h_closes AS
SELECT m.month, ((m.month + interval '1 month')::date + time '06:30') AT TIME ZONE s.tz AS started_at,
       ((m.month + interval '1 month')::date + time '06:00') AT TIME ZONE s.tz + interval '1 second' AS at
  FROM h_settings s,
       generate_series((date_trunc('month', s.epoch AT TIME ZONE s.tz) - interval '12 months')::date,
                       (date_trunc('month', s.epoch AT TIME ZONE s.tz) - interval '1 month')::date,
                       interval '1 month') g, LATERAL (SELECT g::date AS month) m
 WHERE ((m.month + interval '1 month')::date + time '06:30') AT TIME ZONE s.tz < s.epoch;
CREATE TEMP TABLE h_months AS
SELECT c.month, x.section_id,
       count(*) FILTER (WHERE x.state IN ('arrived', 'no-show'))::int AS bookings,
       count(*) FILTER (WHERE x.state = 'no-show')::int AS no_shows,
       round(count(*) FILTER (WHERE x.state = 'no-show')::numeric
             / count(*) FILTER (WHERE x.state IN ('arrived', 'no-show')), 4) AS no_show_rate,
       count(*) FILTER (WHERE x.state = 'no-show' AND x.listed)::int AS listed_no_shows,
       round(count(*) FILTER (WHERE x.state = 'no-show' AND x.listed)::numeric
             / nullif(count(*) FILTER (WHERE x.state = 'no-show'), 0), 4) AS listed_share
  FROM h_closes c CROSS JOIN h_settings s
  JOIN LATERAL (
    SELECT coalesce(b.section_id, 0) AS section_id,
           CASE WHEN b.cancelled_at <= c.at THEN 'cancelled'
                WHEN b.state = 'arrived' AND b.arrived_at <= c.at THEN 'arrived'
                WHEN b.state = 'no-show' AND b.starts_at + s.nsm <= c.at THEN 'no-show'
                ELSE 'booked' END AS state,
           EXISTS (SELECT 1 FROM h_lists l WHERE l.id = b.id) AS listed
      FROM h_b b
     WHERE b.local_day >= c.month AND b.local_day < (c.month + interval '1 month')::date
       AND b.booked_at <= c.at) x ON true
 GROUP BY c.month, x.section_id
HAVING count(*) FILTER (WHERE x.state IN ('arrived', 'no-show')) > 0;
CREATE TEMP TABLE h_close_runs AS
WITH r AS (
  INSERT INTO runs (purpose, job, started_at, finished_at, rows_read, rows_written)
  SELECT 'vet-noshow-calls', 'close-noshow-month', c.started_at, c.started_at + interval '2 seconds',
         coalesce(n.n, 0), coalesce(n.n, 0)
    FROM h_closes c LEFT JOIN (SELECT month, count(*)::int AS n FROM h_months GROUP BY month) n USING (month)
   ORDER BY c.month
  RETURNING id, started_at)
SELECT c.month, r.id FROM r JOIN h_closes c USING (started_at);
INSERT INTO noshow_monthly (month, section_id, bookings, no_shows, no_show_rate, listed_no_shows, listed_share, run_id)
SELECT m.month, m.section_id, m.bookings, m.no_shows, m.no_show_rate, m.listed_no_shows, m.listed_share, r.id
  FROM h_months m JOIN h_close_runs r USING (month)
 ORDER BY m.month, m.section_id;

DROP TABLE h_close_runs, h_months, h_closes, h_lists, h_runs, h_feat, h_read, h_feeds, h_days, h_b, h_settings;
