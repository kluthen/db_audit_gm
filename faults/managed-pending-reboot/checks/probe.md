# Probe — managed-pending-reboot

Descriptive only. As `player`, on the bastion:

1. `fogbank servers`: the server's status reads `pending reboot`.
2. `fogbank params {server}`: the parameter set lists the setting with its
   new value, and "Pending a reboot:" names it.
3. The console (`/console/` on the bastion's web site), Servers, then the
   server: the same status and pending setting; its events show no reboot
   since the setting was changed.
4. `psql -h {server} -U admin -d postgres -c "SELECT name, setting,
   pending_restart FROM pg_settings WHERE pending_restart"`: the setting,
   `pending_restart` true; `SHOW {setting}` gives the old value. For
   `shared_preload_libraries` with `pg_stat_statements`: `SELECT * FROM
   pg_stat_statements LIMIT 1` fails with "pg_stat_statements must be
   loaded via shared_preload_libraries".

Expected: all four from the hand-over, with no load. After `fogbank reboot
{server}` (about ten seconds of downtime), the status is `available`, no
setting is pending, and the view answers.
