-- data.sql of vet-noshow-calls' target, office (purpose 17, spec D904; the
-- shape of purpose 12's, vet-working-time): the no-show call list, in the
-- back office's database. The GM copies it into the primary's (records')
-- data file after office.sql (copied once for every periodic purpose);
-- load-data streams that file into psql as postgres, connected to postgres.
-- The planted past is material/history.sql's.
--
-- Three layers, each row carrying the run that wrote it (run_id, office's
-- runs): the raw copy, appended, never updated; the bookings, one row a
-- booking in its last state, typed; the call list and the months. A local
-- day is the customer's (sched_settings.timezone), never UTC. Kept (game
-- values, purged by feed-noshow): the raw copy 13 months, the bookings and
-- the call lists 90 days, the months 5 years.
\connect office
SET ROLE office;

-- feed-noshow's resume mark, one row: the latest booked_at it copied and the
-- moment of its last extraction (the standby's clock). Bookings booked or
-- cancelled since (ten minutes' overlap) are read again; a state change with
-- no stamp of its own (booked to arrived or no-show) is caught by re-reading
-- every booking held as still booked whose start has passed.
CREATE TABLE noshow_watermarks (
    name      text        PRIMARY KEY,
    booked_at timestamptz NOT NULL,
    at        timestamptz NOT NULL,
    run_id    bigint      REFERENCES runs (id));

-- The raw layer: each run's copy of the bookings it read, as read, dated by
-- the extraction (the standby's clock); appended only, its replay. The
-- consultations, imaging and surgery bookings; the twelve columns the
-- reading role is granted, never the free-text notes (T24).
CREATE TABLE noshow_raw_bookings (
    run_id        bigint      NOT NULL REFERENCES runs (id),
    extracted_at  timestamptz NOT NULL,
    booking_id    integer     NOT NULL,
    type_id       integer,
    kind          text,
    section_id    integer,
    animal_id     integer,
    starts_at     timestamptz,
    ends_at       timestamptz,
    state         text,
    source        text,
    booked_at     timestamptz,
    cancelled_at  timestamptz,
    cancel_reason text,
    PRIMARY KEY (run_id, booking_id));
CREATE INDEX noshow_raw_bookings_extracted_idx ON noshow_raw_bookings (extracted_at);

-- The intermediate layer: one row a booking, its last state as last read
-- (extracted_at), typed, upserted on booking_id. Computed: its local day,
-- ISO weekday and hour, the lead from booking to start in local days, the
-- animal's first visit (no arrived booking of the animal before this one's
-- start) and its no-shows in the 12 months before the booking's local day,
-- as the agenda held them at the extraction.
CREATE TABLE noshow_bookings (
    booking_id         integer     PRIMARY KEY,
    type_id            integer     NOT NULL,
    kind               text        NOT NULL CHECK (kind IN ('consultation', 'imaging', 'surgery')),
    section_id         integer,
    animal_id          integer,
    starts_at          timestamptz NOT NULL,
    ends_at            timestamptz NOT NULL,
    state              text        NOT NULL CHECK (state IN ('booked', 'arrived', 'no-show', 'cancelled')),
    source             text        NOT NULL CHECK (source IN ('phone', 'desk', 'follow-up', 'referral', 'request',
                                                              'exchange', 'planned')),
    booked_at          timestamptz NOT NULL,
    cancelled_at       timestamptz,
    cancel_reason      text,
    local_day          date        NOT NULL,
    local_weekday      smallint    NOT NULL CHECK (local_weekday BETWEEN 1 AND 7),
    local_hour         smallint    NOT NULL CHECK (local_hour BETWEEN 0 AND 23),
    lead_days          integer     NOT NULL,
    first_visit        boolean,
    animal_noshows_12m integer     NOT NULL,
    extracted_at       timestamptz NOT NULL,
    run_id             bigint      NOT NULL REFERENCES runs (id));
CREATE INDEX noshow_bookings_day_idx ON noshow_bookings (local_day);
CREATE INDEX noshow_bookings_pending_idx ON noshow_bookings (starts_at) WHERE state = 'booked';

-- The rules each run checks on what it read (R1 to R3 blocking: the day's
-- list is then not published; R4, the day's volume, a warning): one row a
-- rule broken, the rows and the first ten booking ids, never a name.
CREATE TABLE noshow_rule_breaches (
    id          bigint    GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id      bigint    NOT NULL REFERENCES runs (id),
    rule        text      NOT NULL CHECK (rule IN ('R1', 'R2', 'R3', 'R4')),
    blocking    boolean   NOT NULL,
    rows        integer   NOT NULL,
    booking_ids integer[] NOT NULL);
CREATE INDEX noshow_rule_breaches_run_idx ON noshow_rule_breaches (run_id);

-- The restitution layer: the day's call list, at most ten bookings starting
-- the day after next (local), still booked: first those booked more than 21
-- days before the score date (tier 1), then those whose animal missed a
-- booking in the 12 months before its day (tier 2), each tier by start, then
-- booking id. A run again on the day republishes it (upserted, the rows no
-- longer listed removed). The reception calls them through the practice
-- software, by the booking.
CREATE TABLE noshow_call_list (
    score_date         date        NOT NULL,
    booking_id         integer     NOT NULL,
    rank               smallint    NOT NULL CHECK (rank BETWEEN 1 AND 10),
    tier               smallint    NOT NULL CHECK (tier IN (1, 2)),
    starts_at          timestamptz NOT NULL,
    section_id         integer,
    type_id            integer     NOT NULL,
    booked_at          timestamptz NOT NULL,
    animal_noshows_12m integer     NOT NULL,
    extracted_at       timestamptz NOT NULL,
    run_id             bigint      NOT NULL REFERENCES runs (id),
    PRIMARY KEY (score_date, booking_id));

-- One row a local month and section (close-noshow-month, the 1st): the
-- bookings kept (arrived or no-show), the no-shows, their rate, and the
-- no-shows that were on a call list, with their share (the call rule's
-- recall; null with no no-show). Section 0 holds the bookings with no
-- section (none at the clinic). Written once.
CREATE TABLE noshow_monthly (
    month           date         NOT NULL,
    section_id      integer      NOT NULL,
    bookings        integer      NOT NULL,
    no_shows        integer      NOT NULL,
    no_show_rate    numeric(5,4) NOT NULL,
    listed_no_shows integer      NOT NULL,
    listed_share    numeric(5,4),
    run_id          bigint       NOT NULL REFERENCES runs (id),
    PRIMARY KEY (month, section_id));
RESET ROLE;

-- office_jobs writes them (the report runner; DELETE for the retention's
-- purge and a republished list), office_reader reads the call list and the
-- months (the reception and the back office's staff), never the raw copy nor
-- the bookings.
GRANT SELECT, INSERT, UPDATE ON noshow_watermarks TO office_jobs;
GRANT SELECT, INSERT, DELETE ON noshow_raw_bookings TO office_jobs;
GRANT SELECT, INSERT, UPDATE, DELETE ON noshow_bookings, noshow_call_list TO office_jobs;
GRANT SELECT, INSERT ON noshow_rule_breaches TO office_jobs;
GRANT SELECT, INSERT, DELETE ON noshow_monthly TO office_jobs;
GRANT SELECT ON noshow_call_list, noshow_monthly TO office_reader;
\connect postgres
