#!/bin/sh
# Plants move-role-superuser-attribute: grants the attribute
# $FAULT_ATTRIBUTE (BYPASSRLS, REPLICATION or SUPERUSER) to the role
# $FAULT_ROLE on the source, as postgres over the node's socket. Idempotent:
# granting an attribute a role holds changes nothing. Fails when the
# attribute is none of the three or the role does not exist.
set -eu
attribute=$(printf '%s' "$FAULT_ATTRIBUTE" | tr '[:lower:]' '[:upper:]')
case $attribute in
    BYPASSRLS|REPLICATION|SUPERUSER) ;;
    *) echo "attribute $FAULT_ATTRIBUTE is not BYPASSRLS, REPLICATION or SUPERUSER" >&2; exit 1 ;;
esac
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d postgres \
    -v role="$FAULT_ROLE" -v attribute="$attribute" >/dev/null <<'SQL'
SELECT format('ALTER ROLE %I WITH %s', :'role', :'attribute')
\gexec
SQL
echo "role $FAULT_ROLE has $attribute on the source."
