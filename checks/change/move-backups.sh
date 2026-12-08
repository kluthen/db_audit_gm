#!/bin/sh
# Change check, a provider-move's "Backups" out of managed (v1.3 master spec
# 9.2; capture W2 §2.10): the target has a backup set up when the `keep`
# constraint names backups. Run as root on the change's to.node (the
# default). No expect.
# Exit 0 "not required" when CHANGE_KEEP does not name backups; else 0 when
# the target has a scheduled backup (an active entry of postgres's crontab
# running pg_basebackup, pg_dump or pg_dumpall, or archive_mode on with a
# non-empty archive_command), 1 when it has none, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

node=${CHANGE_TO_NODE:-$(hostname)}
named=$(pg -d postgres -v keep="${CHANGE_KEEP:-[]}" <<'SQL'
SELECT CASE WHEN jsonb_typeof(:'keep'::jsonb) = 'array' THEN ((:'keep'::jsonb) ? 'backups')::text END
SQL
) || { echo "cannot read CHANGE_KEEP on $node."; exit 2; }
case $named in
    true) ;;
    false) echo "not required: the keep constraint names no backups."; exit 0 ;;
    *) echo "CHANGE_KEEP is not a JSON list."; exit 2 ;;
esac
nl='
'
if tab=$(crontab -l -u postgres 2>/dev/null); then
    IFS=$nl
    for line in $tab; do
        trimmed=${line#"${line%%[! 	]*}"}
        case $trimmed in ''|'#'*) continue ;; esac
        case $trimmed in
            *pg_basebackup*|*pg_dumpall*|*pg_dump*)
                unset IFS
                echo "a backup is set up on $node: postgres's crontab runs $trimmed"
                exit 0 ;;
        esac
    done
    unset IFS
fi
archive=$(pg -d postgres -c "SELECT current_setting('archive_mode') || '|' || current_setting('archive_command')") || {
    echo "cannot read the archiving settings of $node."; exit 2; }
mode=${archive%%|*} command=${archive#*|}
if [ "$mode" != off ] && [ -n "$command" ]; then
    echo "a backup is set up on $node: archive_mode $mode, archive_command $command"
    exit 0
fi
echo "no backup set up on $node."
exit 1
