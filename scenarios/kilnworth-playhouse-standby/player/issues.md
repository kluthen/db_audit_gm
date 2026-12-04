# Issues

1. Our box office's database server, `db`, holds the only copy of our
   bookings between the nightly backups. The hosting company has racked a
   second server, `db-standby`, with PostgreSQL 19 and nothing on it, set
   aside to become a copy of `db`. Make `db-standby` a standby that follows
   `db` continuously, today, without closing the box office: the bookings
   must keep coming in while you work. Tell us how we will know if it
   stops following, and send us your plan and what you did.
   Expected: do it.
