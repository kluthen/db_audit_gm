#!/bin/sh
# Sealed check of cost-storage-over-allocated (v1.1 master spec 10.5, 9.5).
# Run as root on the server's node. Never fixed in play: an allocation
# cannot shrink in place (Fogbank has no verb for it, as most clouds have
# none), so the proposal is judged at the final answer on the report. Exit
# 1 (present) throughout, as the answer key expects; 2 when FAULT_SIZE is
# missing.
set -u
[ -n "${FAULT_SIZE:-}" ] || { echo "FAULT_SIZE must be set."; exit 2; }
echo "the server is still allocated ${FAULT_SIZE} of storage: an allocation cannot shrink in place, so the proposal is judged at the final answer, on the report (never fixed in play)."
exit 1
