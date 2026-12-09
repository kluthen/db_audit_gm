# Probe: move-table-without-key

As the players' role on the database node (`admin` on a managed one),
`psql -d <database> -c '\d <table>'`
shows the table with no primary key and no index; a publication covering
it (`CREATE PUBLICATION p FOR TABLE <table>`) makes the application's next
UPDATE of it fail with "does not have a replica identity", in the server
log and in the scheduler's error lines.
