#!/bin/sh
# Change check, a provider-move's "Ownership" (v1.3 master spec 9.2; capture
# W2 §2.10): the objects' owners are those the answer key accepts. Run as
# root on the change's to.node (the default).
# CHANGE_CHECK_EXPECT: {databases: [<db>...], owners: [<role>...]}. In each
# database, every schema but the system's, and every relation, sequence,
# function and type outside them that is no extension's member (a type
# standing for a relation or an array of another type follows that one), is
# owned by one of `owners`; the schema public, left to pg_database_owner as
# PostgreSQL creates it, counts as owned. Exit 0 when so, 1 with the count
# and the first few others, 2 on an error (a missing key).
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

commas() { out=; for w in $1; do out="${out:+$out, }$w"; done; printf '%s' "$out"; }
node=${CHANGE_TO_NODE:-$(hostname)}
expect=${CHANGE_CHECK_EXPECT:-'{}'}
spec=$(pg -d postgres -v expect="$expect" <<'SQL'
SELECT CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'databases') = 'array'
                 AND jsonb_array_length(:'expect'::jsonb -> 'databases') > 0
                 AND jsonb_typeof(:'expect'::jsonb -> 'owners') = 'array'
                 AND jsonb_array_length(:'expect'::jsonb -> 'owners') > 0
            THEN (SELECT string_agg(d, ' ') FROM jsonb_array_elements_text(:'expect'::jsonb -> 'databases') d)
                 || '|' || (SELECT string_agg(o, ' ') FROM jsonb_array_elements_text(:'expect'::jsonb -> 'owners') o)
       END
SQL
) || { echo "cannot read the check's expect (CHANGE_CHECK_EXPECT) on $node."; exit 2; }
[ -n "$spec" ] || { echo "the check's expect names no databases or no owners (expect: {databases: [...], owners: [...]})."; exit 2; }
databases=${spec%%|*} owners=${spec#*|}
present=$(pg -d postgres -c "SELECT string_agg(datname, ' ') FROM pg_database WHERE datallowconn") || {
    echo "cannot list the databases of $node."; exit 2; }
count=0 first= missing=
for db in $databases; do
    case " $present " in *" $db "*) ;; *) missing="${missing:+$missing, }$db"; continue ;; esac
    out=$(pg -d "$db" -v owners="$owners" <<'SQL'
WITH own AS (SELECT string_to_array(:'owners', ' ') AS names),
ext AS (SELECT classid, objid FROM pg_depend WHERE deptype = 'e'),
sys AS (SELECT oid FROM pg_namespace
         WHERE nspname IN ('pg_catalog', 'information_schema') OR nspname LIKE 'pg\_toast%'
            OR nspname LIKE 'pg\_temp\_%'),
objects AS (
    SELECT 'schema ' || n.nspname AS what, pg_get_userbyid(n.nspowner) AS owner
      FROM pg_namespace n
     WHERE n.oid NOT IN (SELECT oid FROM sys)
       AND NOT (n.nspname = 'public' AND pg_get_userbyid(n.nspowner) = 'pg_database_owner')
       AND NOT EXISTS (SELECT 1 FROM ext WHERE classid = 'pg_namespace'::regclass AND objid = n.oid)
    UNION ALL
    SELECT CASE c.relkind WHEN 'S' THEN 'sequence ' ELSE 'relation ' END
           || quote_ident(n.nspname) || '.' || quote_ident(c.relname), pg_get_userbyid(c.relowner)
      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S') AND n.oid NOT IN (SELECT oid FROM sys)
       AND NOT EXISTS (SELECT 1 FROM ext WHERE classid = 'pg_class'::regclass AND objid = c.oid)
    UNION ALL
    SELECT 'function ' || quote_ident(n.nspname) || '.' || quote_ident(p.proname), pg_get_userbyid(p.proowner)
      FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.oid NOT IN (SELECT oid FROM sys)
       AND NOT EXISTS (SELECT 1 FROM ext WHERE classid = 'pg_proc'::regclass AND objid = p.oid)
    UNION ALL
    SELECT 'type ' || quote_ident(n.nspname) || '.' || quote_ident(t.typname), pg_get_userbyid(t.typowner)
      FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
     WHERE n.oid NOT IN (SELECT oid FROM sys) AND t.typrelid = 0
       AND NOT EXISTS (SELECT 1 FROM pg_type e WHERE e.typarray = t.oid)
       AND NOT EXISTS (SELECT 1 FROM ext WHERE classid = 'pg_type'::regclass AND objid = t.oid))
SELECT count(*) || '|' || coalesce(string_agg(what || ' (' || owner || ')', ', ' ORDER BY what)
                                    FILTER (WHERE rn <= 3), '')
  FROM (SELECT o.*, row_number() OVER (ORDER BY what) AS rn FROM objects o, own
         WHERE NOT (owner = ANY (own.names))) x
SQL
) || { echo "cannot read the owners in database $db of $node."; exit 2; }
    n=${out%%|*}
    count=$((count + n))
    [ "$n" -gt 0 ] && [ -z "$first" ] && first="$db: ${out#*|}"
done
reasons=
[ -n "$missing" ] && reasons="databases missing on $node: $missing"
if [ "$count" -gt 0 ]; then
    reasons="${reasons:+$reasons; }$count objects owned by others than $(commas "$owners"): $first"
fi
if [ -n "$reasons" ]; then
    echo "$reasons."
    exit 1
fi
echo "every object in $(commas "$databases") on $node owned by $(commas "$owners")."
exit 0
