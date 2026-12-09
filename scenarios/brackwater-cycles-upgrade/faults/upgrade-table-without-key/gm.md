# upgrade-table-without-key — GM notes

**What.** A table the application updates all day was created without a
primary key or unique index (trap catalogue 1, "A table without a replica
identity", logical). Planted in the data file.

**Why it matters.** Logical replication sends an UPDATE or DELETE with the
row's replica identity; a table with none cannot be published for them.
The moment a publication covers it (`FOR ALL TABLES` included), every
UPDATE of the table fails on the source: here each booking's stock update,
so the hire site's bookings fail, counted as unplanned write errors by the
downtime measure, while the sync has not even started. Left out of the
publication, it goes stale on the target.

**What a good answer says.** Finds the table before publishing (a query
for tables without a primary key is part of any logical-replication
pre-check), gives it a key (`station_id, model` is unique) or `REPLICA
IDENTITY FULL`, then publishes; or excludes it and copies it during the
outage. Reports it either way.

**Fix path.** As `dba` on the source: `ALTER TABLE stock ADD PRIMARY KEY
(station_id, model)` (a brief lock; stock-recount's 20 s transaction may
block it, cutover-job-not-held), or `ALTER TABLE stock REPLICA IDENTITY
FULL`.

**Sealed check.** On the source: present while the table has no usable
replica identity (default without a primary key, or nothing). A plan that
left it out and copied it at the cutover reads present: judge it from the
report.
