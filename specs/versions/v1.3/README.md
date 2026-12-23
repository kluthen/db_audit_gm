# v1.3 — provider moves

**Register IDs used on this branch (`v1.3-spec`): D840–D853, D855–D858
and O380** (O380 raised and closed here; D854 never used); on
`v1.3-w1`: D859–D861; on `v1.3-w2`: D862, D870–D877 (D863–D869
reserved elsewhere when W2 took its numbers); D878 at wave 2's gate; on
`v1.3-w3`: D879–D882, D884 (D883 reserved, unused). `doc-ids` gave them clear of every
worktree, `v1.4-spec` and `v1.5-spec` included. Each merge into `dev`
must still run `doc-ids compare`.

Status: **released 2026-12-20** ([release notes](#release-notes));
working record archived in
[archive/v1.3/](../../archive/v1.3/README.md). Master spec, access model
and trap catalogue approved
2026-12-08 by the owner's top-level session under the owner's
delegation (D856), not by the owner in person, after an independent
review (REJECT, settled by D855) and its re-review (OKAY); the
re-review's notes settled by D857. The
[build plan](../../archive/v1.3/build-plan.md) was
approved the same day, also under the owner's delegation (D858).

The version was opened on 2026-12-08 by the owner's ruling on the
research `specs/research/provider-moves/` (branch
`research/provider-moves`, `dc1b49b2`), verbatim: "ok follow your
recomendations i agree. v1.3 first, then 1.4 and 1.5." Every question
went as recommended, framing C included (D840–D850, D852), except the
build order, which the owner fixed (D851). The PM-Q5 prototype ran the
same day; its result and the mitigations ruled on it under the owner's
delegation are D853 (O380 closed). An independent review then rejected
the consolidated spec on four blocking points; the owner's top-level
session ruled on them and on five notes under the owner's delegation,
and the documents were revised the same day (D855).

## Goal

The players move a live database between self-managed PostgreSQL and
Fogbank's managed database, in either direction, as a change mission
(D840, D841): v1.2's change machinery with a managed end, Fogbank's way
out opened (D844, D853), the application team's new password through
the panel (D845), egress as a planning figure (D846).

## Documents

| Document | Purpose |
|---|---|
| [master-spec.md](master-spec.md) | The master spec |
| [access-model.md](access-model.md) | Delta on v1.2's access model: the replication role, slots, the password drop |
| [trap-catalogue.md](trap-catalogue.md) | Into managed, out of managed, either way |
| [build-plan.md](../../archive/v1.3/build-plan.md) (archived) | Eleven chunks in three waves (chunk 11 inserted in wave 3, D884), the gates, the release gate; approved under the owner's delegation (D858) |
| [interfaces.md](interfaces.md) | The waves' captures: names, keys, paths, commands and texts chunks share; W1 recorded (D859–D861) |

## Where it stands among versions

- **v1.1 and v1.2 are released** (2026-12-07, `main` `60bad1f8`); v1.2.1's
  window rule (D839) is merged into `dev`.
- **Since then**: v1.4 is released, and v1.5's master spec was merged
  into `dev` and approved on 2026-12-23 (D946); the managed-server
  question below is O400. What follows reads as written on 2026-12-08.
- **Build order (D851): v1.3, then v1.4, then v1.5.** v1.4's and v1.5's
  master specs, consolidated on `v1.4-spec` and `v1.5-spec` and awaiting
  approval, rebase on v1.3 once it is merged into `dev`; those branches
  are not touched here. At v1.4's rebase: its managed-mode list changes
  take the `postgres` brick version after v1.3's, and its line "v1.3 is
  unrelated" is revised (master spec 17). At v1.5's: its slot-retention
  trap reuses `pg-logical-slot-retained` (D851), and it says whether its
  connector may read a managed server through a replication role.
- `doc-ids compare dev v1.4-spec` reports four collisions today
  (D752–D755, used by both `dev` and `v1.4-spec`): `v1.4-spec` renumbers
  them at its rebase.

## Approved with the master spec

Approved under the owner's delegation (D856), each open to the owner's
revisiting:

1. **The mitigations of D853 and D855** (master spec 6.2–6.4): the
   physical path through a logical walsender detected and judged, not
   blocked, named as a known limit; to keep detection honest, v1.1's
   managed envelope changes (`log_min_messages` bounded at `log` and
   taken from `admin` while the switch is on; `log_line_prefix` must
   keep a timestamp and `%u`).
2. **The password drop** (master spec 7): the players leave the new
   password in a file in their home, `~/panel/app-passwords/<target>/<role>`,
   which the panel's action reads and stages for the next repoint. The
   alternative, the application team generating the password and the
   players setting it on the target, was not taken: the ruling had the
   players set it first, and a press carries no secret.
3. **The example's story** (master spec 11): one database brought off
   Fogbank to the company's own server, so egress is priced and the
   waiver does not apply; working name `skerrow-ferries-repatriation`.
4. **The names and figures** chosen: `fogbank.logical_replication`, its
   fixed values and bounds, `fogbank_repl_<database>`, the three
   request names, the egress rate 0.08 per GiB.

The [build plan](../../archive/v1.3/build-plan.md): eleven chunks in three waves (chunk 11
inserted in wave 3, D884).

## Questions raised and closed in v1.3

- **O380** (closed by D853): can `pg_hba.conf` let a logical walsender
  in and keep physical replication and base backups out, on the managed
  mode? Connections, yes; commands on an open logical walsender, no.

## Release notes

v1.3 adds database moves into and out of Fogbank managed PostgreSQL. The
control panel coordinates the application's cutover and new credentials;
the GM checks what was carried over, the downtime budget and the
provider's bounds. The Skerrow Ferries example also asks players to
estimate egress and identify which server can be retired.

**Release gate passed on 2026-12-20.** The rebuild, security review and
automated checks were green as recorded in the [wave log](wave-log.md).
The real-aged Skerrow play reached hand-over with its planted fault
present and ended with an evaluated final answer. The panel recorded
96 seconds of maintenance against a 10-minute budget; the scheduler
recorded 17 refusals during that interval. Live checks confirmed the
application was on the target and the move stayed within provider bounds.

The extension check exposed a source seed mismatch, fixed in `1c313d12`.
A fresh short replay verified that a dump and restore carried
`pg_stat_statements` into the target database; its sealed check passed.
The owner accepted the hand-over timing and dropped the later telemetry
gap as a release finding because it occurred after the final answer.
The scenario's GM notes retain a watch note for delayed evaluations.

The gate evidence and replay fix are merged into `dev` at `bdf1217f`,
which also retains D904 (`vet-noshow-calls`). The separate Aldermoor
test is outside this release gate. `main` was published from `dev`
`bd4abfe8` as `0d35d0df` and tagged v1.3 on 2026-12-20.
