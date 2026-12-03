# v1.2 — Wave log

The execution record of the [build plan](build-plan.md): preflights,
gates, what moved and why, reports to the owner, cost figures.

## Wave 1 (started 2026-12-03)

**Chunks**: 1 (format, loader), 2 (engines in the tools), 3
(`scheduler` 0.5.0). Branch `v1.2-w1`, worktree
`/home/bastien/work/db_audit_gm-wt/v1.2-w1`, cut from `dev` `52d5bdc`
(the merge of `v1.2-plan`; `doc-ids compare dev v1.2-plan`: 0
collisions).

**Gates at the start**: G1 and G6 done (spec D773). **G2 waived for
wave 1's start** by the owner (2026-12-03, morning: "let's work on
v1.2"; v1.1's release gate stays deferred to the evening). Risk taken:
fixes from v1.1's gate that land on `dev` (`provider.py`, `fill.py`,
the faults, the example) are merged into `v1.2-w1` before its gate.
G3 is not needed in wave 1 unless chunk 3 adds a package.

**Preflight**: no intent record, no data register (plan, "Read
first"). The W1 captures go to spec-writer, into the new
`specs/versions/v1.2/panel-interfaces.md`.
