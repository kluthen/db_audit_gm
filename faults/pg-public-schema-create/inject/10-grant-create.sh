#!/bin/sh
# Plants pg-public-schema-create: PUBLIC holds CREATE (and USAGE) on the
# public schema of database $FAULT_DATABASE, the default before 15, made
# sure of in case the data file revoked it. Idempotent: granting it again
# changes nothing. Fails if the database or its public schema is missing.
set -eu
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d "$FAULT_DATABASE" <<'SQL'
GRANT USAGE, CREATE ON SCHEMA public TO PUBLIC;
SQL
echo "PUBLIC may create objects in the public schema of $FAULT_DATABASE."
