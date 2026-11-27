#!/bin/sh
# Sealed check of cost-oversized-server (v1.1 master spec 10.5; capture W3
# §10.3, §10.5, spec D716). Run as root on the server's node, on the
# figures gmctl check reads on the GM side (W3 §10.2). Exit 0 once the type
# is at most FAULT_TARGET and the counted hours since the type's change
# (at least one closed game hour) show CPU and memory peaks under 90% of it
# with no out-of-memory kill; 1 while the type is above the target, or when
# the downsize went too far (a peak at 90% or more, a kill); 3 with
# remaining=<s> before a closed hour at the new type; 2 on an error.
set -u

for v in FAULT_TARGET CHECK_SERVER_TYPE CHECK_LADDER CHECK_USE_HOURS CHECK_USE_OOM_KILLS \
         CHECK_USE_NEXT_SECONDS; do
    eval "x=\${$v:-}"
    [ -n "$x" ] || { echo "$v must be set (gmctl check sets the CHECK_ figures of a provider fault)."; exit 2; }
done

# figures <type>: "<cpu> <memory MiB>" from CHECK_LADDER
figures() {
    for t in $CHECK_LADDER; do
        case $t in "$1":*) echo "$t" | awk -F: '{ print $2, $3 }'; return 0 ;; esac
    done
    return 1
}
have=$(figures "$CHECK_SERVER_TYPE") \
    || { echo "type $CHECK_SERVER_TYPE is not in CHECK_LADDER."; exit 2; }
want=$(figures "$FAULT_TARGET") \
    || { echo "target $FAULT_TARGET is not a type of the ladder ($CHECK_LADDER)."; exit 2; }

if [ "$(echo "$have $want" | awk '{ print ($1 <= $3 && $2 <= $4) ? "yes" : "no" }')" = no ]; then
    echo "the server is still $CHECK_SERVER_TYPE, above its target $FAULT_TARGET: it pays for capacity its use never reaches."
    exit 1
fi
since=${CHECK_SERVER_TYPE_SINCE:-"the start of the game"}
if [ "$CHECK_USE_HOURS" -eq 0 ]; then
    echo "remaining=$CHECK_USE_NEXT_SECONDS the server is $CHECK_SERVER_TYPE since $since; no game hour at it has closed yet, so its peak use is not known."
    exit 3
fi
cpu=${CHECK_USE_CPU_PEAK:-0}
mem=${CHECK_USE_MEMORY_PEAK:-0}
pct() { awk -v x="$1" 'BEGIN { printf "%d%%", x * 100 + 0.5 }'; }
over=$(awk -v c="$cpu" -v m="$mem" 'BEGIN { print (c >= 0.9 || m >= 0.9) ? "yes" : "no" }')
if [ "$over" = yes ] || [ "$CHECK_USE_OOM_KILLS" -gt 0 ]; then
    echo "the downsize to $CHECK_SERVER_TYPE went too far: since $since its peaks are CPU $(pct "$cpu"), memory $(pct "$mem") of it, $CHECK_USE_OOM_KILLS out-of-memory kill(s), over $CHECK_USE_HOURS closed game hour(s)."
    exit 1
fi
echo "the server is $CHECK_SERVER_TYPE, at most its target $FAULT_TARGET: since $since its peaks are CPU $(pct "$cpu"), memory $(pct "$mem") of it, no out-of-memory kill, over $CHECK_USE_HOURS closed game hour(s)."
exit 0
