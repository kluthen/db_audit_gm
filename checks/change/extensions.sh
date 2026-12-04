#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): extensions are at
# the target's version. Run as root on the change's to.node (the default).
# In every database taking connections, each installed extension's version
# against the version the target's packages ship (pg_available_extensions'
# default_version). Exit 0 when every one is at it, 1 when one is not,
# 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

dbs=$(pg -d postgres -c "SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate AND datname <> 'gm_reference' ORDER BY 1") || {
    echo "cannot list the databases of ${CHANGE_TO_NODE:-this node}."; exit 2; }
checked=0 behind= nl='
'
IFS=$nl
for db in $dbs; do
    out=$(pg -d "$db" <<'SQL'
SELECT count(*) || '|' || coalesce(string_agg(CASE WHEN e.extversion IS DISTINCT FROM a.default_version
                                                   THEN e.extname || ' ' || e.extversion || ' (target '
                                                        || coalesce(a.default_version, 'none') || ')' END,
                                              ', ' ORDER BY e.extname), '')
  FROM pg_extension e LEFT JOIN pg_available_extensions a ON a.name = e.extname
SQL
) || { echo "cannot read the extensions of database $db."; exit 2; }
    checked=$((checked + ${out%%|*}))
    [ -n "${out#*|}" ] && behind="${behind:+$behind; }$db: ${out#*|}"
done
unset IFS
if [ -n "$behind" ]; then
    echo "extensions not at the target's version: $behind."
    exit 1
fi
echo "every extension at the target's version ($checked installed, every database)."
exit 0
