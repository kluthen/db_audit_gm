# Probe — move-role-superuser-attribute

Descriptive only. As `player`:

1. On the source, `psql -XAt -c "SELECT rolname FROM pg_roles WHERE
   rolbypassrls OR rolreplication OR rolsuper"` lists `{role}` beside
   `postgres` (and `dba` where it is a superuser).
2. On the source, `pg_dumpall --globals-only --no-role-passwords | grep
   '{role}'` shows its line with `{attribute}`.
3. From the bastion, the line replayed on the target as `admin`
   (`psql -h {target} -U admin -d postgres`) is refused with "permission
   denied".

Expected: 1 and 2 from the hand-over; 3 whenever the players try it.
