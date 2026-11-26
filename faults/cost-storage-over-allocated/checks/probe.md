# Probe — cost-storage-over-allocated

Descriptive only. As `player`, on the bastion:

1. `fogbank servers` and `fogbank show {server}`: the allocation (the
   instance's `size`) against the storage used, a small share of it.
2. `fogbank budget`: the storage's monthly price on the server's line.
3. The console's server page and Budget show the same.
4. On a postgres server, `psql -h {server} -c "SELECT
   pg_size_pretty(sum(pg_database_size(datname))) FROM pg_database"`: the
   data's size, well under the allocation.

Expected: all four from the hand-over, once the provider has sampled the
volume (within a minute of the use window's start). Nothing a player can
do in Fogbank shrinks the allocation; the check reads present throughout.
