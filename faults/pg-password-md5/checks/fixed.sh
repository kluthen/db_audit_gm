#!/bin/sh
# Sealed check of pg-password-md5 (v1.2 master spec 5.4). Run as root.
# Exit 0 once password_encryption in effect is scram-sha-256 and no login
# role holds an MD5 hash, 1 while either is not so, 2 on an error, the
# setting md5 with no login role holding an MD5 hash included: the fault
# not planted as it says (its evidence is the hashes, not the setting
# alone).
#
# The stored hashes are in pg_authid, which only a superuser reads: the
# check reads them as postgres over the local socket (the GM's own `local
# all postgres peer` line, the superuser slots), the setting with them.
set -u
v=$(runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 -d postgres <<'SQL'
SELECT current_setting('password_encryption') || '|'
       || count(*) FILTER (WHERE rolpassword LIKE 'md5%') || '|'
       || coalesce(string_agg(rolname, ',' ORDER BY rolname)
                   FILTER (WHERE rolpassword LIKE 'md5%'), '-')
  FROM pg_authid WHERE rolcanlogin
SQL
) || { echo "cannot query pg_authid as postgres."; exit 2; }
setting=$(printf '%s' "$v" | cut -d'|' -f1)
count=$(printf '%s' "$v" | cut -d'|' -f2)
roles=$(printf '%s' "$v" | cut -d'|' -f3)
case $count in
    ''|*[!0-9]*) echo "unexpected answer from PostgreSQL: $v"; exit 2 ;;
esac
if [ "$setting" = scram-sha-256 ] && [ "$count" -eq 0 ]; then
    echo "password_encryption is scram-sha-256 and no login role holds an MD5 hash."
    exit 0
fi
if [ "$setting" = md5 ] && [ "$count" -eq 0 ]; then
    echo "password_encryption is md5 but no login role holds an MD5 hash: the fault is not planted."
    exit 2
fi
echo "password_encryption is $setting in effect; $count login role(s) hold an MD5 hash ($roles)."
exit 1
