# Probe — capacity-undersized-server

Descriptive only. As `player`, on the bastion:

1. `fogbank show {server}`: memory at the type's limit at the job's time,
   an out-of-memory kill per run since the use window's start.
2. The console's server page shows the same against the type.
3. The runner's log (`/var/log/scheduler/scheduler.log`): each run of the
   job has a `phase=start` and no `phase=end status=ok` (on a postgres
   server, the run ends in error after the backend's kill).

Expected: all three after the job's first run. After a resize to an
expected type or larger, the check reads too soon until the job's next
run, then fixed once it completes.
