# Story

Wrayholme Allotment Society rents out about four hundred allotment plots
on four sites around the village of Wrayholme, in {{customer_timezone}}:
North Field, Riverside, Mill Lane and the Orchard. Its members sign in to
the society's members' site to see their plots, their tenancies and what
they have paid.

A volunteer wrote the members' system in 2011; the site was rebuilt in
2019 on the same database, and the database has kept everything since:
the members, the plots, every tenancy and every payment. The society has
now paid Fenwick Data, a small analytics firm, to design a new schema for
the site's next release. Fenwick Data installed it, empty, on a new
server, `db-new`, and wrote a mapping from the old tables to the new ones:
`~/mapping-v1.md`. The two schemas are in `~/legacy-schema.sql` and
`~/target-schema.sql`.

The members' site keeps running on the old server, `db`, while you work:
it reads the members' tables and records each sign-in in `logins`, which
the new release keeps elsewhere and the mapping leaves out. Nobody changes
the members, plots, tenancies or payments today. Fenwick Data's analysts
are still reviewing their mapping and have said they may send a revision
this morning.

The society's treasurer, who has kept the books since the beginning,
wants every member, tenancy and payment in the new schema, nothing lost
and nothing quietly changed, and a list of whatever the analysts need to
decide.
