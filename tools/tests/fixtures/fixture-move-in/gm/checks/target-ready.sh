#!/bin/sh
# valid_when of cutover-stop (v1.2 capture W2 §11; brackwater-cycles-upgrade's,
# its target renamed): run as root on cloud-db before the stop's actions,
# never blocking. Exit 0 when cloud-db has an enabled
# subscription whose every table is synchronised (srsubstate r or s), 1
# otherwise, the reason on the first line.
set -u
out=$(/usr/local/lib/gm/check-psql -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>/dev/null
SELECT d.datname FROM pg_database d WHERE d.datallowconn AND NOT d.datistemplate
SQL
) || { echo "not ready: cloud-db does not answer."; exit 1; }
for db in $out; do
    r=$(/usr/local/lib/gm/check-psql -d "$db" -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>/dev/null
SELECT count(*) FILTER (WHERE s.subenabled) || '|' ||
       coalesce((SELECT count(*) FROM pg_subscription_rel r JOIN pg_subscription s2 ON s2.oid = r.srsubid
                 WHERE s2.subdbid = (SELECT oid FROM pg_database WHERE datname = current_database())
                   AND r.srsubstate NOT IN ('r', 's')), 0) || '|' ||
       coalesce((SELECT count(*) FROM pg_subscription_rel r JOIN pg_subscription s2 ON s2.oid = r.srsubid
                 WHERE s2.subdbid = (SELECT oid FROM pg_database WHERE datname = current_database())), 0)
  FROM pg_subscription s WHERE s.subdbid = (SELECT oid FROM pg_database WHERE datname = current_database())
SQL
) || continue
    case $r in
        0\|*|'') ;;
        *\|0\|0) ;;
        *\|0\|*) echo "ready: an enabled subscription in $db, its ${r##*|} tables synchronised."; exit 0 ;;
        *) n=${r#*|}; echo "not ready: in $db, ${n%%|*} table(s) of the subscription not yet synchronised."; exit 1 ;;
    esac
done
echo "not ready: no enabled subscription with tables on cloud-db."
exit 1
