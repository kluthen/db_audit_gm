# DO NOT READ IF YOU ARE A PLAYER OR A STUDENT

# fixture-fogbank: Fixture scenario for the loader's Fogbank servers

A test fixture of tools/tests (v1.1 build plan, chunk 1), not a game: a
bastion, `db` (a managed-db server, `mem.m`) and `archive` (a vm server,
`std.s`), both on the scenario's own `postgres` 0.6.0. One fault instance,
`f1` (`fixture-random-page-cost`) on `archive`. Authoritative files:
`scenario.yaml` and `gm/answer-key.yaml`.
