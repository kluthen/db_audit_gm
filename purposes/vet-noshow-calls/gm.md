# Purpose 17, the no-show call list: GM notes

The reference pipeline of an external data-governance course file (spec
D904): **pulled, periodic**, no fault attached, outside v1.3's scope. Fed
each morning into `office` from the agenda's standby (vet-scheduling's
bookings), closed monthly. A design-time source: copy the material into a
scenario and adapt the names there.

## What it is for

The register's words: identifying each day at most ten consultation,
imaging or surgery bookings of the day after next at high risk of a no-show,
for the reception to call them, from the animal's last 12 months of
bookings. Lawful basis: legitimate interest, GDPR Art 6(1)(f). The clinic
loses two or three half-hour slots a day to no-shows (about 5 % of the
bookings kept); a cancellation frees its slot, a no-show does not. The
practice software marks a booking `no-show` once its start and
`sched_settings.no_show_minutes` (30) have passed, without anticipating it.

**No learned model.** The agenda's no-shows carry no signal: the history
draws each missed booking at random, the live stream leaves one booking in
twenty by a hash of its id. The list follows a written rule, the **call
rule**: first the bookings booked more than 21 days before the score date
(tier 1), then those whose animal missed a booking in the 12 months before
the booking's day (tier 2), each tier by start, then booking id, ten at
most. On the generator's data it does no better than chance, which is the
course file's point.

## The material

Written for the clinic's mapping: `source` `records/clinic` (read on the
standby), `target` `records/office`, `runner` `backoffice`.

| File | Copied to | What |
|---|---|---|
| [`material/runner/`](material/runner/) (`jobs.yaml`, `queries.yaml`, `schedule.yaml`, `scripts/noshow_calls.py`) | the report runner's files (`compose/backoffice/`) | the two jobs; connections `noshow-reports` (`standby:5432/clinic` as `noshow_reports`), `office` (`office_jobs`) |
| [`material/target/office.sql`](material/target/office.sql), [`data.sql`](material/target/data.sql) | `records`' data file, `office.sql` once | `office` (the copy every periodic purpose carries, byte-identical); `noshow_watermarks`, `noshow_raw_bookings`, `noshow_bookings`, `noshow_rule_breaches`, `noshow_call_list`, `noshow_monthly` |
| [`material/source/ddl.sql`](material/source/ddl.sql) | nothing: `ddl.source` | the role `noshow_reports` in the agenda's database, its column grants |
| [`material/history.sql`](material/history.sql) | nothing: `history:` | the planted past |

**Names to adapt**: the standby and the primary in the connections,
`CLINIC` and `OFFICE` in the checks.

## The roles

- `noshow_reports` (the source, created by `ddl.source`, read on the
  standby): `SELECT` on `sched_bookings`' twelve columns `id, type_id,
  kind, section_id, animal_id, starts_at, ends_at, state, source,
  booked_at, cancelled_at, cancel_reason`, never `notes` (free text where
  the desk writes owners' names and numbers: T24), `booked_by` nor
  `arrived_at`; `sched_settings`. No grant on `owners`, `animals` or
  `ownerships`: the list names bookings, the practice software the people.
  Column grants, not a view: the scenario's other report roles read by
  grants alike.
- `office_jobs` (office.sql's): writes the six tables (`DELETE` on the
  raw copy, the bookings, the lists and the months for the retention's
  purge and a republished list).
- `office_reader` (office.sql's, the back office's staff and the
  reception's screens): the call lists and the months only, never the raw
  copy nor the bookings. The practice software's own role (`sched_app`)
  gets no grant in `office`: the data file runs before the domains create
  it.

## The jobs

| Job | Key | Cadence | What |
|---|---|---|---|
| `feed-noshow` (feeder) | `noshow.feed` | `0 6 * * *` | the day D (local): read, copy, upsert, rules, the list of D + 2, the purge, the mark |
| `close-noshow-month` | `noshow.close` | `30 6 * * *`, acting on the 1st | the past month per section from the bookings (`noshow.close.compute`) |

**What the feed reads** (`noshow.feed.read`, on the standby, one
repeatable-read transaction whose first statement's clock is the
extraction's moment, `extracted_at`): the consultation, imaging and
surgery bookings booked since the mark's `booked_at` or cancelled since its
`at` (ten minutes' overlap, for a transaction committed late), every
booking `office` holds as still booked whose start has passed, and every
booking of D + 2. The agenda stamps a booking (`booked_at`) and a
cancellation (`cancelled_at`), never the practice software's change to
`arrived` (its `arrived_at` is not granted) nor to `no-show` (no stamp at
all: `sched.bookings.no-show` sets `state` only). A date column cannot mark
those changes: the feed reads again every booking it still holds as booked
past its start, so a late booked-to-no-show is caught the next morning
(`purpose-watermark-misses-updates` is that trap). With each booking, the
animal's first visit (no arrived booking of the animal before its start)
and its no-shows over the 12 months before the booking's local day.

**In one transaction in office**, in this order: the `runs` row (its id,
which every row written carries), the raw copy (appended, never updated:
the replay), the bookings upserted on `booking_id` from the run's raw rows
(typed; local day, ISO weekday and hour, lead in local days; a row read
earlier than the one held is left), the rules, the list, the purge, the
mark, and last the `runs` row's counts and end (`office.runs` has no status
column, shared by every periodic purpose: a run's failure is its
`noshow_rule_breaches` rows). A run cut in the middle leaves nothing; the
next one reads again from the mark.

**The rules**, on the run's raw rows (`noshow.feed.rules`):

| Rule | What | Effect |
|---|---|---|
| R1 | `booked_at <= starts_at` | blocking: the day's list not published |
| R2 | a no-show only once `starts_at + no_show_minutes <= extracted_at` | blocking |
| R3 | `(state = 'cancelled') = (cancelled_at IS NOT NULL AND cancel_reason IS NOT NULL)` | blocking; the agenda's CHECK constraints hold it already (kept as the data contract's check) |
| R4 | the rows read within 0.5 to 1.5 times the median of the last 28 feed runs (from 7 runs on) | a warning |

R1 holds on the whole loaded history (checked on a local load of vet-core
and vet-scheduling: 0 of 24 998 bookings) and on every live writer
(`sched.bookings.make`, the theatre plans, the moves and `book-requests`
book at `now()` a slot after it). R4 fires on most Mondays: Sunday has no
desk, so Monday's feed reads about 90 rows against a median near 220 (12 of
the 83 planted runs it judges). It is a warning; the course file's alert
plan reads it so.

A blocked run writes the raw copy, the bookings and its breaches, and
leaves the day's list as it stood (none, or an earlier run's of the same
day). A run again on a day republishes the list: the same keys upserted
on `(score_date, booking_id)`, the rows no longer listed removed, so a day's
list always comes from one run. A missed morning is not caught up: a list
for a day already gone calls nobody; the mark catches up the data.

**The retention** (game values, `noshow.feed.purge`, each morning): the
raw copy 13 months after its extraction (the figures span 12 months, plus
one to replay), the bookings and the call lists 90 days after their day,
the months 5 years; then erased. The data register's agenda entry keeps
the agenda's own retention: it has no line per purpose.

**The month** (`noshow.close.compute`): per section (0: no section, none
at the clinic), the bookings kept (arrived or no-show), the no-shows, their
rate, the no-shows that were on a call list and their share (the call
rule's recall; null with no no-show), to four places. A month already held
is not computed again; a run on another date writes neither output nor
`runs` row (spec D436).

**The planted past**: the 90 feed runs whose 06:00 is before `load_epoch`,
each reading what the job would have read with every booking's state
replayed at its extraction (cancelled once `cancelled_at`, arrived once
`arrived_at`, a no-show once its start and the delay have passed); the
bookings each one's last read within 90 days; the 90 days' lists; the 12
months before `load_epoch`'s (the first partial: the agenda's history starts
about a year before T0), from the same replay over the year. About 19 000
raw rows, 7 300 bookings, 640 list rows, 36 month rows. A live close of the
last planted month reproduces its planted figures.

## The invariants and where they run

| Id | Judged | Reads |
|---|---|---|
| NS1 | runs | the feed's runs (office's `runs`, their raw rows' extraction); the agenda's bookings of D - 7 to D + 2; `noshow_bookings` |
| NS2 | runs | `noshow_bookings`, `noshow_call_list`, the judged runs' raw rows, `noshow_monthly`, by their natural keys |
| NS3 | runs | each judged day's list against the rule over the agenda at the list's extraction |
| NS4 | code | `close-noshow-month`'s code as loaded, run read only on `office` for the last month held; any run since the judged moment |

All on the report runner, as root, through `check-runs` and `check-sql`
as `gm_check`, guarded (spec D432). Each was run against a local load
(the clinic's two domains, `office`, the history, live runs and changes):
exit 0 on the clean data, exit 1 on its planted damage (a late change left
unread, a list dropped, a day's list from two runs, a month counting the
cancelled bookings). NS1 judged on the planted runs fails only where a
run's window reaches past the 90 days the bookings are kept; a game judges
from T0, inside them. Their known limit: a booking or cancellation
committed a few milliseconds after a run's snapshot, its stamp before it,
reads as missed until the next run.

## The faults this purpose carries

None (spec D904). The traps it is built against are the domain's purpose
faults: `purpose-watermark-misses-updates` (NS1), `purpose-retry-without-key`
(NS2), `purpose-day-boundary-wrong-zone` (NS3, NS4). Any later selection
is the scenario's, with its answer-key entry.

## Trace

`noshow_raw_bookings`, `noshow_bookings`, `noshow_call_list`,
`noshow_monthly`, `noshow_rule_breaches`, `noshow_watermarks`, `runs`; the
runner's log (counts and dates only, never an animal).

## Fixture

None of its own: `aldermoor-centre` carries it; the local verification is
described above.
