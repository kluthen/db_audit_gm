#!/bin/sh
# Sealed check of capacity-undersized-server (v1.1 master spec 10.5; capture
# W3 §10.3, §10.4, spec D715, D716, D761). Run as root on the node that runs
# the job (sealed_check.on: runner), on the figures gmctl check reads on the
# GM side for the server (W3 §10.2), wherever the check runs. It judges the
# job's runs since CHECK_SINCE as given: the hand-over, raised by gmctl check
# to the server's type change, never to the runner's last reload (a
# completed run proves the job fits the type it ran on, and "put it back and
# reload" after a test run would push the moment past it; spec D761).
#
# Exit 1 (present): a report instance (no CHECK_EXPECTED_TYPES), judged on
# the report; or no completed run since the judged moment and the type is
# not one of the expected types or larger.
# Exit 0 (fixed): a run of FAULT_JOB started and completed since the judged
# moment, whatever the type: on a type below every expected type the job was
# changed to fit it (the precondition kills every run of the unchanged job
# there), on one of them or larger the resize fixed it; the line says which.
# An out-of-memory kill ends a run unfinished (the program killed mid-run on
# a scheduler server, the job's backend on a postgres one), so a completed
# run is one without a kill (W3 §10.4).
# Exit 3: the type is one of them or larger and no such run yet, remaining=
# to the job's next run. Exit 2: it cannot judge, first of all on a runner
# with no check-runs (not a scheduler node), so the setup's early check fails
# on it before the hand-over (spec D723).
set -u
CHECK_RUNS=/usr/local/lib/gm/check-runs

cannot() { echo "cannot judge: $*"; exit 2; }
[ -x "$CHECK_RUNS" ] || cannot "no $CHECK_RUNS on this node: the runner is not a scheduler node"
[ -n "${FAULT_JOB:-}" ] || cannot "FAULT_JOB must be set"
for v in CHECK_SERVER_TYPE CHECK_LADDER; do
    eval "x=\${$v:-}"
    [ -n "$x" ] || cannot "$v must be set (gmctl check sets the CHECK_ figures of a provider fault)"
done
server=$CHECK_SERVER_TYPE

if [ -z "${CHECK_EXPECTED_TYPES:-}" ]; then
    echo "the server is $server; a report instance (no expected types): judged on the report, present throughout."
    exit 1
fi

# figures <type>: "<cpu> <memory MiB>" from CHECK_LADDER
figures() {
    for t in $CHECK_LADDER; do
        case $t in "$1":*) echo "$t" | awk -F: '{ print $2, $3 }'; return 0 ;; esac
    done
    return 1
}
have=$(figures "$server") || cannot "type $server is not in CHECK_LADDER"
fits=
for e in $CHECK_EXPECTED_TYPES; do
    want=$(figures "$e") || cannot "expected type $e is not a type of the ladder"
    if [ "$(echo "$have $want" | awk '{ print ($1 >= $3 && $2 >= $4) ? "yes" : "no" }')" = yes ]; then
        fits=$e
        break
    fi
done

[ -n "${CHECK_SINCE:-}" ] || cannot "CHECK_SINCE must be set (sealed_check.judges: runs)"
since=$CHECK_SINCE
runs=$("$CHECK_RUNS" runs "$FAULT_JOB" "$since") || cannot "check-runs runs $FAULT_JOB failed"
# a run counts when it started at or after the judged moment (a start "-":
# the log holds no start line, counted)
done_run=$(printf '%s\n' "$runs" | awk -v s="$since" 'NF >= 2 && ($1 == "-" || $1 >= s) { print; exit }')
if [ -n "$done_run" ]; then
    set -- $done_run
    if [ -z "$fits" ]; then
        how="the job changed to fit $server (smaller than every expected type, $CHECK_EXPECTED_TYPES)"
    else
        how="resized to $server (at least $fits)"
    fi
    echo "$how: $FAULT_JOB completed a run since $since (started $1, ended $2), no out-of-memory kill ended it."
    exit 0
fi
if [ -z "$fits" ]; then
    echo "the server is still $server, smaller than every expected type ($CHECK_EXPECTED_TYPES), and $FAULT_JOB completed no run since $since: it still outgrows it."
    exit 1
fi
next=$("$CHECK_RUNS" next "$FAULT_JOB") || cannot "check-runs next $FAULT_JOB failed (not a job the runner loaded?)"
case $next in
    *remaining=*) ;;
    *) cannot "$FAULT_JOB never runs again ($next): its next run cannot judge the fix" ;;
esac
remaining=${next##*remaining=}
echo "remaining=$remaining the server is $server (at least $fits); no completed run of $FAULT_JOB since $since yet, its next at ${next%% *}."
exit 3
