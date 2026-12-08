# Probe — move-objects-owned-by-postgres

Descriptive only. As `player`:

1. On the source, `psql -d {database} -XAt -c "SELECT relname FROM pg_class
   WHERE relowner = 'postgres'::regrole AND relkind = 'r' AND relnamespace =
   'public'::regnamespace"` lists {tables}.
2. On the source, `pg_dump -s {database} | grep 'OWNER TO postgres'` shows
   a line for each.
3. From the bastion, a restore keeping owners onto the target as `admin`
   fails on those lines ("must be able to SET ROLE postgres"); with
   `--no-owner` they belong to `admin`.

Expected: 1 and 2 from the hand-over; 3 whenever the players try it.
