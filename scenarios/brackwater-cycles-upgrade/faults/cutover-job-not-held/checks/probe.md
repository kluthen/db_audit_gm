# Probe: cutover-job-not-held

As `player` on the scheduler node, `cat /srv/scheduler/jobs/jobs.yaml`
shows the job every five minutes in the day; the panel's game page says
which jobs Freeze holds. After a Freeze, `grep 'job=<job>'
/var/log/scheduler/scheduler.log` shows its runs going on.
