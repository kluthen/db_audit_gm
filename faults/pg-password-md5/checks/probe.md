# Probe — pg-password-md5

Descriptive only. As `player`, from the bastion or the database node:
`psql -XAt -c 'SHOW password_encryption'` reads `md5`; as `dba`, `psql
-XAt -c "SELECT rolname FROM pg_authid WHERE rolpassword LIKE 'md5%'"`
lists the application roles.

Expected: `md5`, and at least one login role listed.
