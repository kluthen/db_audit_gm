# Probe — pg-definer-path-unpinned

Descriptive only. As `player`, on the node:

1. `psql -d {DATABASE} -c "SELECT proname, prosecdef, proconfig FROM pg_proc
   WHERE oid = '{FUNCTION}'::regprocedure"`: `prosecdef` true, no
   `search_path` among `proconfig`.
2. `psql -d {DATABASE} -c '\dn+ public'`: `PUBLIC` holds `CREATE` (`=UC`).
3. As `{ROLE}`: `CREATE TEMP TABLE` with a name the function reads
   unqualified, filled, then `SELECT * FROM {CALL}`: the rows come from the
   temporary table, read with the function owner's rights.

Expected: all three from the planting.
