#!/bin/sh
# Plants pg-logical-slot-retained: creates the logical replication slot
# $FAULT_SLOT_NAME in database $FAULT_DATABASE, with the output plugin
# $FAULT_PLUGIN (pgoutput by default), unless a slot of that name exists.
# Idempotent: a second run finds the slot and creates nothing. As postgres
# over the node's own socket, a superuser's session: on a managed-db server
# the managed mode's revocations of the slot functions do not stop it
# (capture W1 §1.8). Fails, PostgreSQL's error on stderr, when wal_level is
# not logical (the fault's precondition). psql's result rows are discarded.
set -eu
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d "$FAULT_DATABASE" \
    -v slot="$FAULT_SLOT_NAME" -v plugin="${FAULT_PLUGIN:-pgoutput}" >/dev/null <<'SQL'
SELECT format('SELECT pg_create_logical_replication_slot(%L, %L)', :'slot', :'plugin')
 WHERE NOT EXISTS (SELECT 1 FROM pg_replication_slots WHERE slot_name = :'slot')
\gexec
SQL
echo "logical replication slot $FAULT_SLOT_NAME exists on $FAULT_DATABASE, with nothing consuming it."
