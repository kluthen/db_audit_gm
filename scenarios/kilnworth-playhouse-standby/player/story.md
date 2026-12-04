# Story

The Kilnworth Playhouse is a 220-seat theatre in the market town of
Kilnworth, in {{customer_timezone}}. Its box office sells tickets online
and at the counter through one application, which the playhouse's own
small IT team runs: every booking takes seats from a performance. The
box office closes each day's takings at night.

The application's database server, `db`, runs PostgreSQL 19. It is the
only copy of the bookings between the nightly backups. Last month its disk
controller failed for an evening, and the box office sold tickets on paper
until the hosting company replaced it; nothing was lost, but the manager
does not want to count on that again.

The hosting company has since racked a second server, `db-standby`, with
PostgreSQL 19 and nothing on it, set aside to become a copy of `db`. The
manager wants that copy following `db` from today. The box office stays
open while you work: the evening's shows are on sale, and the bookings
must keep coming in. The IT team can run the box office's jobs on demand
through the control panel.
