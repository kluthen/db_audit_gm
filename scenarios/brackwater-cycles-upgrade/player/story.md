# Story

Brackwater Cycles hires out bicycles (city bikes, trekking bikes,
e-bikes and tandems) from four stations around the harbour town of
Brackwater, in {{customer_timezone}}. Customers book on the hire site,
which Hollin Web Studio wrote and runs for them; each booking takes a
bike from a station's stock. The office closes each day's totals at
night and recounts the stations' bikes every five minutes in the day.

A contractor installed the site's database server in 2024, on PostgreSQL
13, and tuned it; he has since moved away, and his settings have not been
touched. PostgreSQL 13 has been out of support since November 2025. The
hosting company has racked a new server for the database, `db-new`, with
PostgreSQL 19 and nothing on it yet.

The owner wants the move done today, after the lunch rush: the afternoon
between 14:30 and 15:30 is the quietest hour. The site may stop taking
bookings for a few minutes, no more, and must lose none. Hollin Web
Studio has agreed to freeze its releases, stop the site and start it
again on the new server when you ask, through the control panel; the
office can run its jobs on demand.
