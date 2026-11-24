# Welcome

Nodes: `bastion` (you are here), `db` (Fogbank's managed PostgreSQL 19) and
`archive` (a Fogbank server running PostgreSQL 19). Open the Fogbank
console from the bastion. Reach `db` with `psql -h db -U admin`; reach
`archive` with `ssh archive`, then `psql`.

Write your report in `~/report.md`.
