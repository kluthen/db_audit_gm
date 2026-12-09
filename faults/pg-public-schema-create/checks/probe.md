# Probe — pg-public-schema-create

Descriptive only. As `player`, from the bastion or the database node:
`psql -XAt -d <database> -c "SELECT has_schema_privilege('public', 'public',
'CREATE')"` reads `t`: the pseudo-role PUBLIC, so every role, may create
objects in the schema.

Expected: `t` in the database named by the instance's `database` parameter.
