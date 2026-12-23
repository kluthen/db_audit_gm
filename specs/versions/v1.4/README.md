# v1.4 — The PL/pgSQL module

**Register IDs used on this branch (`v1.4-spec`): D756–D758,
D885–D892, D900 onward, O381 and O382**, from `doc-ids`. D893–D899 are
left to v1.3's release gate (branch `v1.3-rg`), which reserved them.
D885–D888 were D752–D755 here until
2026-12-09, renumbered when `dev` (v1.3 built) was merged in, since
`dev` had used D752–D755 for v1.1's G5. O336, raised on
`research/plpgsql`, closed here. The research's own decisions,
D734–D739, came with the branch. Each merge into `dev` must still run
`doc-ids compare`.

Status: **approved by the owner on 2026-12-09** ("specs are approved",
D900): the master spec, its access model and its trap catalogue,
D885–D892 and the three readings below; O381 and O382 settled as
recommended (D901, D902). The documents were written on the owner's
word ("have the spec writer consolidate these new versions", D885),
after the owner accepted every recommendation the research still held
(D886–D888 and D756–D758, closing O336). Its
[build plan](build-plan.md), v1 of 2026-12-09, awaits the owner's
approval (its G1): nine chunks in three waves.

**Revised on 2026-12-09** after `dev` (v1.3 built, D851's order) was
merged in: the brick version after v1.3's 0.8.0 and the managed mode's
lists beside v1.3's (D889); what a provider move meets in a database
carrying the module, replacing "v1.3 is unrelated" (D890); the game
assistant, which reaches no database, its deny rules unchanged (D891);
two questions for the owner raised (O381, O382). An independent
review (REJECT, three findings) fixed the same day: a purpose's module
material in its per-part form (D892), the open points pointed to
wherever they bear, `gm_check`'s reach corrected.

## Goal

The customer's systems use server-side code the way real shops do, and
the game makes it a subject: players read it, measure it and fix it,
and its failure points become faults (D734). An optional module of a
game (D736), trusted languages only (D737), players reporting, editing
or creating code (D738), tests short (D739). A full scenario around it
comes later.

## Scope

In v1.4 (master spec 2): the `plpgsql` brick option (D758);
plpgsql_check in the `postgres` image (D886); module material in the
existing domains and purposes (D887); the players' reading, measuring
and fixing, and their documentation; Fogbank's managed database amended
(D756); the exporter query and Grafana panel (D757); the trap
catalogue, two short faults written and tested, one fixture scenario.
The control panel's run-now from v1.2 for short tests; version traps
to upgrade missions (D888).

Out: untrusted languages, orafce and dblink (D737); a full scenario
(D736); tests of the tail and real-load traps (D739); event-trigger
traps on a managed server; pgwatch's function metric.

## Definition of done

Master spec section 17: the option, the brick, the module material,
the two faults, Fogbank's two new requests, the monitoring query and
panel, one short fixture scenario played through (under thirty
minutes, minimal environment, fake-aged, no real-aging run), the game
assistant, security, and the specs and skills.

## Confirmed with the approval

Master spec 18's three readings of the accepted recommendations,
approved with it (D900):

1. **plpgsql_check in every engine-19 image**, inert until created, the
   option governing the module material, the documentation and the
   faults (D886, D758): the options model keeps one image per brick
   (v0.5 master spec 7.1); engine 19 only (D902).
2. **One format addition**: `module_material:` in `domain.yaml` and
   `purpose.yaml` (D887); the faults reuse `requires_option: plpgsql`
   rather than D758's `option_present` (D901).
3. **The exporter's reach**: one data source, one database's function
   series (D757).

The two points raised at the re-read of 2026-12-09, settled as
recommended: **O381** by D901 (`requires_option: plpgsql`, no new
field); **O382** by D902 (plpgsql_check and the option on engine 19
only, the loader refusing the option elsewhere).

Not taken with the approval: an extra trap row, audit triggers on a
logical-replication target's unpublished tables (D900; master spec 18).

## Gates before the build plan

1. **The owner's approval** of the master spec, its access model and
   its trap catalogue, with the three readings above: done 2026-12-09
   (D900).
2. **v1.2 and v1.3 built first** (master spec 13; D851): met. v1.2's
   control panel and its `run-job` are on `dev`; v1.3's three waves are
   merged into `dev` (`999183aa`), its release gate running. The build
   plan starts from v1.3's released `dev`.
3. **Dependency checks by the security-advisor**: the preflight of
   `postgresql-19-plpgsql-check` done 2026-12-09, 2.11.1-1.pgdg13+1
   clear with no new package; 2.12.1 pinned at build time if the
   trixie index carries it then, else 2.11.1 (D903; master spec 7.1).
   Still to do: a 2.12.1 pin's check if taken, whatever carries the
   exporter's query, and the post-change checks (the build plan's
   gates).
4. **v1.1's master spec 7.4 and 7.5**: amended by v1.4 (D756), not on
   v1.1's branches; v1.1's master spec gets a status note pointing to
   v1.4's master spec 9 when v1.4 merges.

## Left to the build

Master spec 18 "Left to the build": how the exporter's query is
carried; the unpinned path fault and fake aging's fill; which definer
function that fault degrades; whether the scheduler runs `CALL`
outside an explicit transaction; a sealed check calling a function as
an application role.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | The consolidated deliverable, approved 2026-12-09 |
| [access-model.md](access-model.md) | Its access model, a delta on v1.3's: no right added on a self-hosted node; the provider's two new requests |
| [trap-catalogue.md](trap-catalogue.md) | The module's trap catalogue: security, performance, concurrency, correctness, operations, monitoring blind spots, fixes that collide, and the later traps |
| [build-plan.md](build-plan.md) | The build plan: nine chunks in three waves, its gates and release gate; approved 2026-12-21 (G1), v10 |
| [interfaces.md](interfaces.md) | The build's captures: W1 (the option, the loader, the module material, the served player page, the exporter's query and panels; D905, D906); W2 (the shop's and the sales reporting purpose's module material, the two faults' mechanics, Fogbank's lists; D907–D909; no customers' audit trigger, D910); W3 (the setup skill's module steps, the scenario document's module line, the fixture's shape, the game assistant's texts; D916, D917) |
| [wave-log.md](wave-log.md) | The wave driver's record |

**The research behind it** is
[specs/research/plpgsql/](../../research/plpgsql/README.md), closed on
2026-12-02 by this consolidation. It holds the drafts, the research log
(the code read, PGDG's packages), the two sourced reports verbatim and
the owner's questions PL-Q1 to PL-Q9. Where the research and this
version differ, this version wins.
