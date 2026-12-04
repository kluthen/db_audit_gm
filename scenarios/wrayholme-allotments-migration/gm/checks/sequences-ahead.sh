#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): every sequence is
# ahead of its column's maximum. Run as root on the change's to.node (the
# default). In every database taking connections, each sequence a column
# owns (serial or identity, an integer or numeric column): its next value
# (start_value when never called, else last_value + increment_by) above the
# column's maximum (below its minimum for a descending one). Exit 0 when
# every one is ahead, 1 when one is not, 2 on an error.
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
SELECT format($f$SELECT %L || '|' || CASE WHEN %s > 0
                   THEN CASE WHEN %s > coalesce(max(%I)::numeric, %s - 1) THEN 'ok' ELSE 'behind' END
                   ELSE CASE WHEN %s < coalesce(min(%I)::numeric, %s + 1) THEN 'ok' ELSE 'behind' END
                   END || '|' || %s || '|' || coalesce(max(%I)::text, '-') FROM %I.%I$f$,
              sn.nspname || '.' || s.relname || ' (' || tn.nspname || '.' || t.relname || '.'
                  || a.attname || ')',
              q.increment_by, nx, a.attname, nx, nx, a.attname, nx, nx, a.attname,
              tn.nspname, t.relname)
  FROM pg_depend d
  JOIN pg_class s ON s.oid = d.objid AND s.relkind = 'S'
  JOIN pg_namespace sn ON sn.oid = s.relnamespace
  JOIN pg_sequences q ON q.schemaname = sn.nspname AND q.sequencename = s.relname
  JOIN pg_class t ON t.oid = d.refobjid
  JOIN pg_namespace tn ON tn.oid = t.relnamespace
  JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = d.refobjsubid
  CROSS JOIN LATERAL (SELECT CASE WHEN q.last_value IS NULL THEN q.start_value::numeric
                                  ELSE q.last_value::numeric + q.increment_by END AS nx) n
 WHERE d.classid = 'pg_class'::regclass AND d.refclassid = 'pg_class'::regclass
   AND d.deptype IN ('a', 'i')
   AND a.atttypid IN ('int2'::regtype, 'int4'::regtype, 'int8'::regtype, 'numeric'::regtype)
 ORDER BY 1
\gexec
SQL
) || { echo "cannot read the sequences of database $db."; exit 2; }
    for line in $out; do
        checked=$((checked + 1))
        rest=${line#*|}
        case $rest in
            behind\|*) n=${rest#behind|}
                       behind="${behind:+$behind; }$db: ${line%%|*} next ${n%%|*}, column max ${n#*|}" ;;
        esac
    done
done
unset IFS
if [ -n "$behind" ]; then
    echo "sequence(s) not ahead of their column: $behind."
    exit 1
fi
echo "every sequence ahead of its column ($checked owned sequence(s), every database)."
exit 0
