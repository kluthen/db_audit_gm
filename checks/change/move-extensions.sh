#!/bin/sh
# Change check, a provider-move's "Extensions" (v1.3 master spec 9.2;
# capture W2 §2.10): each listed extension is present on the target, or
# replaced as the answer key accepts. Run as root on the change's to.node
# (the default).
# CHANGE_CHECK_EXPECT: {extensions: [{name, database, or: [<name>...]}]}.
# Each `name`, or one of its `or`, is installed in `database`. Exit 0 when
# every one is, 1 naming each that is not, 2 on an error (a missing key).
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
# one line per entry: <database>|<name>|<name> <or>...; `error|<i>` for a malformed one
wanted=$(pg -d postgres -v expect="$expect" <<'SQL'
SELECT CASE WHEN jsonb_typeof(e -> 'name') = 'string' AND jsonb_typeof(e -> 'database') = 'string'
                 AND coalesce(jsonb_typeof(e -> 'or'), 'array') = 'array'
            THEN (e ->> 'database') || '|' || (e ->> 'name') || '|'
                 || concat_ws(' ', e ->> 'name', (SELECT string_agg(o, ' ')
                                  FROM jsonb_array_elements_text(coalesce(e -> 'or', '[]')) o))
            ELSE 'error|' || i END
  FROM jsonb_array_elements(CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'extensions') = 'array'
                                 THEN :'expect'::jsonb -> 'extensions' ELSE '[]' END)
       WITH ORDINALITY AS x(e, i)
SQL
) || { echo "cannot read the check's expect (CHANGE_CHECK_EXPECT) on $node."; exit 2; }
[ -n "$wanted" ] || { echo "the check's expect names no extensions (expect: {extensions: [{name, database, or}]})."; exit 2; }
present=$(pg -d postgres -c "SELECT string_agg(datname, ' ') FROM pg_database WHERE datallowconn") || {
    echo "cannot list the databases of $node."; exit 2; }
missing= checked=0 nl='
'
IFS=$nl
for line in $wanted; do
    unset IFS
    case $line in error\|*) echo "expect.extensions[$((${line#error|} - 1))]: not {name, database, or: [<name>...]}."; exit 2 ;; esac
    db=${line%%|*} rest=${line#*|}
    name=${rest%%|*} names=${rest#*|}
    checked=$((checked + 1))
    found=
    case " $present " in
        *" $db "*)
            found=$(pg -d "$db" -v names="$names" <<'SQL'
SELECT string_agg(extname, ' ') FROM pg_extension WHERE extname = ANY (string_to_array(:'names', ' '))
SQL
) || { echo "cannot read the extensions of database $db on $node."; exit 2; } ;;
    esac
    if [ -z "$found" ]; then
        alt=${names#"$name"}
        alt=${alt# }
        missing="${missing:+$missing; }$name${alt:+ (or $alt)} not in $db"
    fi
    IFS=$nl
done
unset IFS
if [ -n "$missing" ]; then
    echo "$missing."
    exit 1
fi
echo "every listed extension present on $node ($checked extension(s))."
exit 0
