#!/bin/sh
# Sealed check of cutover-job-not-held: run as root on the scheduler node;
# reads its log only. Exit 1 while no freeze has been held yet (the job
# would run through it), or when a run of FAULT_JOB started while jobs were
# held and before the application was repointed (from a `control
# op=hold-jobs status=done` line to the next `control op=repoint
# status=done` or `control op=release-jobs status=done`: after the repoint
# it writes to the target); exit 0 when a freeze was held and no run of the
# job started within it; 2 on an error.
set -u
LOG=/var/log/scheduler/scheduler.log
[ -r "$LOG" ] || { echo "cannot read $LOG."; exit 2; }
awk -v job="$FAULT_JOB" '
    $2 == "control" && / op=hold-jobs / && / status=done/ { held = 1; freezes++; since = $1; next }
    $2 == "control" && / op=(release-jobs|repoint) / && / status=done/ { held = 0; next }
    held && $2 == "run" && (" " $0 " ") ~ (" job=" job " ") && / phase=start/ { runs++; last = $1 }
    END {
        if (!freezes) { print "no freeze held yet: " job " is not among the held jobs and would run through it."; exit 1 }
        if (runs) { print job " started " runs " run(s) while jobs were held, before the repoint, the last at " last ": it wrote to the source mid-cutover."; exit 1 }
        print "no run of " job " started while jobs were held before the repoint (" freezes " freeze(s), the last from " since ")."; exit 0
    }' "$LOG"
