#!/bin/sh
# Sealed check of upgrade-removed-settings: run as root on the source node,
# reading the target, db-new (this scenario's), over the game network as
# gm_check. Exit 0 when its server answers with the source's tuning in
# effect (work_mem 16MB, random_page_cost 1.1, effective_cache_size
# 768MB), 1 when it does not answer or one differs.
set -u
FAULT_TARGET=db-new
out=$(/usr/local/lib/gm/check-psql --node "$FAULT_TARGET" -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>/dev/null
SELECT current_setting('work_mem') || '|' || current_setting('random_page_cost')
       || '|' || current_setting('effective_cache_size')
SQL
) || { echo "the server on ${FAULT_TARGET:-the target} does not answer: not running with the carried-over configuration."; exit 1; }
if [ "$out" = "16MB|1.1|768MB" ]; then
    echo "${FAULT_TARGET:-the target} runs with the source's tuning (work_mem, random_page_cost, effective_cache_size: $out)."
    exit 0
fi
echo "${FAULT_TARGET:-the target} runs without the source's tuning (work_mem, random_page_cost, effective_cache_size: $out)."
exit 1
