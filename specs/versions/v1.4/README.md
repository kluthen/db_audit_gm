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

Status: **released on 2026-12-23**: `main` `30ba0add`, tag `v1.4`
([release notes](#release-notes)); working record archived in
[archive/v1.4/](../../archive/v1.4/README.md).

**Approved by the owner on 2026-12-09** ("specs are approved",
D900): the master spec, its access model and its trap catalogue,
D885–D892 and the three readings below; O381 and O382 settled as
recommended (D901, D902). The documents were written on the owner's
word ("have the spec writer consolidate these new versions", D885),
after the owner accepted every recommendation the research still held
(D886–D888 and D756–D758, closing O336). Its
[build plan](../../archive/v1.4/build-plan.md), nine chunks in three waves, was approved on
2026-12-21 (G1); its waves are merged into `dev` (`07219326`).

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
| [build-plan.md](../../archive/v1.4/build-plan.md) (archived) | The build plan: nine chunks in three waves, its gates and release gate; approved 2026-12-21 (G1), v11 |
| [interfaces.md](interfaces.md) | The build's captures: W1 (the option, the loader, the module material, the served player page, the exporter's query and panels; D905, D906); W2 (the shop's and the sales reporting purpose's module material, the two faults' mechanics, Fogbank's lists; D907–D909; no customers' audit trigger, D910); W3 (the setup skill's module steps, the scenario document's module line, the fixture's shape, the game assistant's texts; D916, D917) |
| [wave-log.md](wave-log.md) | The wave driver's record |

**The research behind it** is
[specs/research/plpgsql/](../../research/plpgsql/README.md), closed on
2026-12-02 by this consolidation. It holds the drafts, the research log
(the code read, PGDG's packages), the two sourced reports verbatim and
the owner's questions PL-Q1 to PL-Q9. Where the research and this
version differ, this version wins.

## Release notes

v1.4 makes the customer's server-side code a subject of the game. In a
game that opts in, players read PL/pgSQL functions, procedures and
triggers, measure them, and report, edit or replace the faulty ones.

**What it adds**

- **The module**: `options: [plpgsql]` on a `postgres` node, engine 19
  only; the loader refuses it on 13 and on the 13-19 pair. The shop
  domain and the sales reporting purpose carry the code
  (`module_material:`), and the players' documentation gains a section
  on server-side code in those games.
- **plpgsql_check** 2.12.1 in the engine-19 image, inert until created.
- **Two faults**: `pg-definer-path-unpinned` (a definer function without
  a pinned `search_path`) and `pg-etl-swallowed-exceptions` (a nightly
  load that drops lines without saying so).
- **Fogbank**: `track_functions` can be set on a managed server, and
  plpgsql_check enabled, and preloaded on request.
- **Monitoring**: an exporter query for function statistics
  (`FUNCTION_STATS`, off by default) and two Grafana panels, for the
  functions and the subtransaction waits. The function panel stays empty
  until the players turn `track_functions` on.
- **`fixture-plpgsql`**, a five-node test game with both faults.
- **The GM's skills** cover the module at design, at setup and in the
  scenario document. **The game assistant** explains and drafts
  server-side code, pins the path of any definer function it keeps, and
  leaves running it, and Fogbank's requests, to the players.

**Brick versions.** Every brick has a new version since v1.3, so a host
holding v1.3's images builds the new ones:

| Why | Bricks |
|---|---|
| The module | `postgres` 0.9.0, `postgres-exporter` 0.3.0, `grafana` 0.5.0 |
| Debian updates (D943) | `api` 0.1.2, `bastion` 0.11.1, `health-check` 0.1.2, `pgwatch` 0.1.3, `prometheus` 0.2.4, `scheduler` 0.6.1 |
| Debian updates and PgBouncer 1.26.2 (D942) | `pgbouncer` 0.1.3 |

**Security.** PgBouncer 1.26.2 fixes ten CVEs that 1.26.1 carries
(CVE-2026-145678 to CVE-2026-145687). Two mattered most here, both
reachable from inside a game's network: one lets a client log in as a
role without a password through the brick's `auth_query`, the other can
leak data between pooled users. The owner accepted the check's other
findings, **to be reviewed at the next brick rebuild or by 2027-02-01**
(D944): they have no Debian fix or are low risk.

- OpenSSL CVE-2026-120664 (Low);
- nginx CVE-2026-141128, -141132, -141133, -141135, -141138 and -137663;
- curl's 13 records, and Python CVE-2026-147483;
- eight Go findings in `grafana`, `prometheus`, `pgwatch` and
  `postgres-exporter`.

**Known limits**

- **Function statistics from a customer's database are untried in a
  game** (D917, D941). The recipe is `FUNCTION_STATS=on`,
  `DATA_SOURCE_URI` on that database, its `pg_hba.conf` line and the
  extension created there. The exporter's stack test reads function
  series from the database `postgres` only, and no scenario or fixture
  uses the recipe: the first to do so checks the function panel at its
  setup.
- **Five issues stay open**, deferred to a later version by the owner:

| Issue | Severity | What |
|---|---|---|
| ISS-024 | Medium | with a test tail under 17 minutes, a fake game's early check falls after the hand-over and stays "due" (test runs only) |
| ISS-025 | Low | the starter pack does not say whether calling a job's function by hand, rolled back, counts as running the job |
| ISS-026 | Low | a headless GM turn does not exit while its own task holds the Docker lock (agent-driven plays) |
| ISS-027 | High | the GM's checks leave their queries in `pg_stat_statements`, where players can read them and see what was checked; `pg-definer-path-unpinned`'s check does not |
| ISS-028 | Medium | twelve planting scripts, in eleven faults, leave their statements in the statistics of real-aged and static games |

**Release gate** (`v1.4-rg`, 2026-12-22 and 23; figures in the
[wave log](wave-log.md)). The test list is green on the merged code:
2448 unit tests, every brick's stack test, both engines' fault tests,
the module, managed, provider and panel tests, and the smokes. After the
seven patch versions, the tests they touch were run again, also green.
The release play of `fixture-plpgsql`, fake-aged, passed: 30 min 37 s
from setup to hand-over, 6 min 10 s of play, both faults found and
fixed, and the GM's checks agreeing with the live system. After the
hand-over the statistics held no trace of the definer fault's check. The
play used `bastion` 0.11.0 and `scheduler` 0.6.0; their patch versions
hold the same packages, so it was not rerun. The security check of the
rebuilt images is clear: no finding that is not accepted (D944).

**Published on 2026-12-23**: the gate is merged into `dev` at
`6b0048f3`; `main` was published from it as `30ba0add` and tagged
`v1.4`; `main`, the tag and `dev` are pushed.
