# Issues

Times are in Skerrow Ferries' time zone, {{customer_timezone}}.

1. **Bringing the bookings home** (expected: the change, done today). The
   board has decided to bring our bookings database home: off Fogbank's
   managed database and onto our own server, `bookings-home`, which
   Portmoral Computing racked in the harbour office last week with
   PostgreSQL 19 and nothing on it. The booking application stays on
   Fogbank under the vendor's contract. Move the `ferries` database there
   today, with the booking site unable to take bookings for ten minutes at
   most, losing no booking. Fogbank backed the database up and we watched
   it with our Prometheus: both must carry on for the new server. Tarrant
   Booking Systems will freeze, stop and restart the booking application
   on the new server, and take its new password, when you ask them through
   the control panel. The board set the transfer's budget on our
   contractor's planning figures, 12 GiB to move and about 0.5 GiB of
   changes a day, not measured on the database: price the transfer on
   them, and tell us if the database says otherwise. Send us your plan,
   with what leaving Fogbank costs in transfer and whether
   Fogbank's exit waiver applies to us, how you would go back, what you
   did, and what we can then stop paying Fogbank for, with the monthly
   saving.

Anything else you find, on the servers, in the databases or in how we
watch them, belongs in your report too.
