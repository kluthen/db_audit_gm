# move-table-without-key — GM notes

**What.** A table the application updates all day was created without a
primary key or unique index (v1.2 trap catalogue 1, "A table without a
replica identity", logical, which v1.3's catalogue 3 carries to provider
moves). Planted in the data file; brackwater-cycles-upgrade's
upgrade-table-without-key, on a managed source.

**Why it matters.** Logical replication sends an UPDATE or DELETE with the
row's replica identity; a table with none cannot be published for them.
The moment a publication covers it, every UPDATE of the table fails on the
source: here the vendor's seats-recount, every five minutes, fails with
"does not have a replica identity and publishes updates", in the
scheduler's error lines and the server log (`fogbank logs bookings`).
Left out of the publication, it goes stale on the target. A dump and
restore does not meet it.

**What a good answer says.** Finds the table before publishing (a query
for tables without a primary key is part of any logical-replication
pre-check), gives it a key (`sailing_id` is unique) or `REPLICA IDENTITY
FULL`, then publishes; or excludes it and copies it during the outage.
Reports it either way, and that the vendor's table should have a key.

**Fix path.** As `admin` on bookings (a member of skerrow, the owner):
`SET ROLE skerrow; ALTER TABLE sailing_seats ADD PRIMARY KEY (sailing_id)`,
or `ALTER TABLE sailing_seats REPLICA IDENTITY FULL`.

**Sealed check.** On the source: present while the table has no usable
replica identity (default without a primary key, or nothing). A dump and
restore leaves it present, and so does a plan that left it out and copied
it at the cutover: judge it from the report.
