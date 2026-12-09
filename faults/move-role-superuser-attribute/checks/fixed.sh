#!/bin/sh
# Sealed check of move-role-superuser-attribute (v1.3 master spec 10). Run
# as root on the target, the node the instance's `target` names
# (sealed_check.on). Exit 0 once the role $FAULT_ROLE exists there without
# the attribute $FAULT_ATTRIBUTE, 1 while it is missing (not carried yet,
# or its line refused) or holds it, 2 on an error.
set -u
case $(printf '%s' "$FAULT_ATTRIBUTE" | tr '[:lower:]' '[:upper:]') in
    BYPASSRLS) column=rolbypassrls ;;
    REPLICATION) column=rolreplication ;;
    SUPERUSER) column=rolsuper ;;
    *) echo "attribute $FAULT_ATTRIBUTE is not BYPASSRLS, REPLICATION or SUPERUSER."; exit 2 ;;
esac
out=$(/usr/local/lib/gm/check-psql -d postgres -Atq -v ON_ERROR_STOP=1 \
    -v role="$FAULT_ROLE" -v column="$column" <<'SQL'
SELECT count(*) || '|' || coalesce(bool_or(r.:"column")::text, '-')
  FROM pg_roles r WHERE r.rolname = :'role'
SQL
) || { echo "cannot read the roles of ${FAULT_TARGET:-the target} as the GM check role."; exit 2; }
case $out in
    0\|*)
        echo "role $FAULT_ROLE does not exist on $FAULT_TARGET: not carried yet, or its line was refused."
        exit 1 ;;
    1\|false)
        echo "role $FAULT_ROLE exists on $FAULT_TARGET without $FAULT_ATTRIBUTE."
        exit 0 ;;
    1\|true)
        echo "role $FAULT_ROLE exists on $FAULT_TARGET and still holds $FAULT_ATTRIBUTE."
        exit 1 ;;
esac
echo "unexpected answer from PostgreSQL: $out"
exit 2
