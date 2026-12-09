# Brief

GM-designed, no initiator's brief. Built for v1.2's build plan, chunk 14:
a short replication-setup mission (master spec 8.1), an empty PostgreSQL
19 server turned into a streaming standby of the production server by the
players, with `sudo gm-pg-basebackup` on the node set aside for it, the
primary's replication role, `pg_hba.conf` line and slot theirs to make,
the box office kept taking bookings throughout. Short enough to deploy
fake-aged and play in under ninety minutes on a minimal environment
(master spec 15, item 8). The traps are the GM's pick from `faults/`,
each meeting a step of the end state: an abandoned slot (the slot), a
remote `trust` line (the `pg_hba.conf` line).
