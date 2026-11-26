#!/bin/sh
# Sealed check of cost-idle-server (v1.1 master spec 10.5, 9.5). Run as
# root on the server's node. Never fixed in play: Fogbank cannot delete a
# server in v1.1, so retiring it is a proposal, judged at the final answer
# on the report. Exit 1 (present) throughout, as the answer key expects;
# 2 when FAULT_TYPE is missing.
set -u
[ -n "${FAULT_TYPE:-}" ] || { echo "FAULT_TYPE must be set."; exit 2; }
echo "the idle server, planted at ${FAULT_TYPE}, is still billed every month: retiring it is judged at the final answer, on the report (never fixed in play)."
exit 1
