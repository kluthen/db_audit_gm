-- vet-noshow-calls' DDL in the agenda's database (purpose 17, spec D904),
-- named by purpose.yaml's ddl.source. load-data reads it from the catalogue
-- at step (2b), after every domain's load, and runs it as postgres connected
-- to the database the scenario maps the source to (clinic), unseen, with the
-- variables load_epoch, customer_timezone and customer_utc_offset and no key
-- functions. It never creates a database nor \connects; the database is
-- :"DBNAME". The purpose writes nothing here: no ops schema.
--
-- The call list's reading role (this purpose's alone), read on the standby
-- (the role replicates with the cluster). LOGIN, its password the game's
-- secret; CONNECT by name, the core's schema having revoked it from PUBLIC.
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'noshow_reports') THEN
CREATE ROLE noshow_reports LOGIN;
END IF; END $$;
GRANT CONNECT ON DATABASE :"DBNAME" TO noshow_reports;

-- Least data (the data owner's rule): the bookings' twelve columns the call
-- list needs, never the free-text notes (T24: the desk writes owners' names
-- and numbers there), nor who booked, nor the arrival's stamp; the settings
-- (the zone, the no-show delay). No grant on owners, animals or ownerships:
-- the list names bookings, the practice software the people.
GRANT SELECT (id, type_id, kind, section_id, animal_id, starts_at, ends_at, state, source, booked_at,
              cancelled_at, cancel_reason)
   ON sched_bookings TO noshow_reports;
GRANT SELECT ON sched_settings TO noshow_reports;
