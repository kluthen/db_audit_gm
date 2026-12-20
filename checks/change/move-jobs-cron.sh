#!/bin/sh
# Change check, a provider-move's "Jobs carried" out of managed (v1.3 master
# spec 9.2; capture W2 §2.10): each listed job runs from its new place, the
# target's cron or pg_cron. Run as root on the change's to.node (the
# default).
# CHANGE_CHECK_EXPECT: {jobs: [{runs: <text>}]}. For each, an active entry
# of postgres's crontab (not a comment, not a variable), or an active row of
# cron.job in a database where pg_cron is installed, whose command holds
# `runs`. Exit 0 when every one has one, 1 naming each that has none, 2 on
# an error (a missing key).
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
expect=${CHANGE_CHECK_EXPECT:-'{}'}
nl='
'
runs=$(pg -d postgres -v expect="$expect" <<'SQL'
SELECT CASE WHEN jsonb_typeof(j -> 'runs') = 'string' AND j ->> 'runs' <> ''
                 AND position(E'\n' IN j ->> 'runs') = 0
            THEN j ->> 'runs' ELSE E'\001' || i END
  FROM jsonb_array_elements(CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'jobs') = 'array'
                                 THEN :'expect'::jsonb -> 'jobs' ELSE '[]' END)
       WITH ORDINALITY AS x(j, i)
SQL
) || { echo "cannot read the check's expect (CHANGE_CHECK_EXPECT) on $node."; exit 2; }
[ -n "$runs" ] || { echo "the check's expect names no jobs (expect: {jobs: [{runs: <text>}]})."; exit 2; }

# the commands: postgres's crontab's active entries, then pg_cron's active jobs
commands=
if tab=$(crontab -l -u postgres 2>/dev/null); then
    IFS=$nl
    for line in $tab; do
        trimmed=${line#"${line%%[! 	]*}"}
        case $trimmed in
            ''|'#'*) continue ;;
            [A-Za-z_]*=*) case ${trimmed%%=*} in *[!A-Za-z0-9_]*) ;; *) continue ;; esac ;;
        esac
        commands="$commands$nl$trimmed"
    done
    unset IFS
fi
dbs=$(pg -d postgres -c "SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate AND datname <> 'gm_reference' ORDER BY 1") || {
    echo "cannot list the databases of $node."; exit 2; }
IFS=$nl
for db in $dbs; do
    has=$(pg -d "$db" -c "SELECT count(*) FROM pg_extension WHERE extname = 'pg_cron'") || {
        unset IFS; echo "cannot read the extensions of database $db on $node."; exit 2; }
    [ "$has" = 0 ] && continue
    jobs=$(pg -d "$db" -c "SELECT replace(command, E'\n', ' ') FROM cron.job WHERE active") || {
        unset IFS; echo "cannot read cron.job in database $db on $node."; exit 2; }
    commands="$commands$nl$jobs"
done

missing= checked=0
for want in $runs; do
    case $want in "$(printf '\001')"*)
        unset IFS; echo "expect.jobs[$((${want#?} - 1))]: not {runs: <text>} (one line)."; exit 2 ;;
    esac
    checked=$((checked + 1))
    case $commands in
        *"$want"*) ;;
        *) missing="${missing:+$missing; }no job running $want from $node" ;;
    esac
done
unset IFS
if [ -n "$missing" ]; then
    echo "$missing."
    exit 1
fi
echo "every listed job runs from $node's cron or pg_cron ($checked job(s))."
exit 0
