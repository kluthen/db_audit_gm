#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2, §16.3): every
# table's row count and a checksum of its key columns match the source as
# it stood when it stopped taking writes. Run as root on the change's
# to.node (the default), for a schema-mapping change: $CHANGE_EXPECTED holds
# the reference migration's figures, `{"tables": [{"target", "rows", "key":
# ["<column>", ...], "checksums": {"<column>": "<md5>"}}]}`. In the database
# of the node that holds every target table, each table's count against
# `rows` and each column's checksum against its md5, computed with §16.3's
# text on its session settings, ordered by the table's `key`, the columns
# the reference ordered its checksums by (spec D809: a mapping's key other
# than the primary key is kept); a table without one (figures written
# before D809) by its primary key, else by the checksummed columns in their
# order (the mapping's default key). Exit 0 when every figure matches, 1
# when one differs or a table is missing, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

[ -n "${CHANGE_EXPECTED:-}" ] || {
    echo "CHANGE_EXPECTED is empty: no expected figures (a schema-mapping change's)."; exit 2; }
dbs=$(pg -d postgres -c "SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate AND datname <> 'gm_reference' ORDER BY 1") || {
    echo "cannot list the databases of ${CHANGE_TO_NODE:-this node}."; exit 2; }
best= best_n=-1 total= nl='
'
IFS=$nl
for db in $dbs; do
    out=$(pg -d "$db" -v expected="$CHANGE_EXPECTED" <<'SQL'
SELECT count(*) FILTER (WHERE to_regclass(CASE WHEN strpos(e->>'target', '.') > 0
           THEN quote_ident(split_part(e->>'target', '.', 1)) || '.'
                || quote_ident(split_part(e->>'target', '.', 2))
           ELSE quote_ident(e->>'target') END) IS NOT NULL) || '|' || count(*)
  FROM json_array_elements((:'expected')::json -> 'tables') AS x(e)
SQL
) || { echo "cannot read CHANGE_EXPECTED against database $db: $CHANGE_EXPECTED"; exit 2; }
    total=${out#*|}
    if [ "${out%%|*}" -gt "$best_n" ]; then best=$db best_n=${out%%|*}; fi
done
unset IFS
[ -n "$total" ] || { echo "no database to read on ${CHANGE_TO_NODE:-this node}."; exit 2; }
if [ "$best_n" -lt "$total" ]; then
    echo "no database on ${CHANGE_TO_NODE:-the target} holds every target table: $best holds $best_n of $total."
    exit 1
fi
out=$(pg -d "$best" -v expected="$CHANGE_EXPECTED" <<'SQL'
SET TimeZone = 'UTC';
SET DateStyle = 'ISO, YMD';
SET IntervalStyle = 'postgres';
SET extra_float_digits = 1;
SET bytea_output = 'hex';
WITH t AS (
    SELECT x.ord, e->>'target' AS target, (e->>'rows')::bigint AS nrows, e->'checksums' AS sums,
           CASE WHEN json_typeof(e->'key') = 'array' THEN e->'key' END AS keycols,
           CASE WHEN strpos(e->>'target', '.') > 0
                THEN quote_ident(split_part(e->>'target', '.', 1)) || '.'
                     || quote_ident(split_part(e->>'target', '.', 2))
                ELSE quote_ident(e->>'target') END AS qt
      FROM json_array_elements((:'expected')::json -> 'tables') WITH ORDINALITY AS x(e, ord)
), k AS (
    SELECT t.*, coalesce(
        (SELECT string_agg(quote_ident(c), ', ' ORDER BY n)
           FROM json_array_elements_text(t.keycols) WITH ORDINALITY AS y(c, n)),
        (SELECT string_agg(quote_ident(a.attname), ', '
                           ORDER BY array_position(i.indkey::int2[], a.attnum))
           FROM pg_index i JOIN pg_attribute a
             ON a.attrelid = i.indrelid AND a.attnum = ANY (i.indkey::int2[])
          WHERE i.indrelid = to_regclass(t.qt) AND i.indisprimary),
        (SELECT string_agg(quote_ident(c), ', ' ORDER BY n)
           FROM json_object_keys(t.sums) WITH ORDINALITY AS y(c, n))) AS keylist
      FROM t
)
SELECT g.q FROM k CROSS JOIN LATERAL (
    SELECT 0::bigint AS n, format($f$SELECT %L || '|rows|' || CASE WHEN count(*) = %s THEN 'ok' ELSE 'bad' END || '|' || count(*) || '|' || %s FROM %s$f$,
                                  k.target, k.nrows, k.nrows, k.qt) AS q
    UNION ALL
    SELECT z.n, format($f$SELECT %L || '|' || %L || '|' || CASE WHEN s = %L THEN 'ok' ELSE 'bad' END FROM (SELECT md5(coalesce(string_agg(coalesce(%I::text, '\N'), E'\n' ORDER BY %s), '')) AS s FROM %s) x$f$,
                       k.target, z.col, z.md, z.col, k.keylist, k.qt)
      FROM json_each_text(k.sums) WITH ORDINALITY AS z(col, md, n)) g
 ORDER BY k.ord, g.n
\gexec
SQL
) || { echo "cannot compute the figures in database $best."; exit 2; }
items=0 bad= IFS=$nl
for line in $out; do
    items=$((items + 1))
    target=${line%%|*} rest=${line#*|}
    case $rest in
        rows\|bad\|*) n=${rest#rows|bad|}
                     bad="${bad:+$bad; }$target: ${n%%|*} rows, expected ${n#*|}" ;;
        *\|bad) bad="${bad:+$bad; }$target.${rest%%|*}: checksum differs" ;;
    esac
done
unset IFS
if [ -n "$bad" ]; then
    echo "the target differs from the source in database $best: $bad."
    exit 1
fi
echo "every table's rows and checksums match the source in database $best ($total table(s), $items figure(s))."
exit 0
