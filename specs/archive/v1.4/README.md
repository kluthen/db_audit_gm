# v1.4 — archive

Status: archived 2026-12-23. v1.4, the PL/pgSQL module, was released
the same day: its release gate passed on `v1.4-rg`, merged into `dev`
(`6b0048f3`); `main` `30ba0add` was published from it, tagged `v1.4`
and pushed (D945, live in [decisions.md](../../decisions.md)). Live
summary: the [v1.4 page](../../versions/v1.4/README.md) and its release
notes, the [v1.4 master spec](../../versions/v1.4/master-spec.md), its
[access model](../../versions/v1.4/access-model.md) and its
[trap catalogue](../../versions/v1.4/trap-catalogue.md).

v1.0 to v1.3 are released and not archived yet: this pass took v1.4
alone, and their entries stay live in both registers.

## Archived files

Kept verbatim; never edited after this pass. The build plan keeps its
name and depth (`specs/versions/v1.4/` to `specs/archive/v1.4/`); its
links to the version's other documents, which stay in
`specs/versions/v1.4/`, no longer resolve from here, as its notice says.
The decision and question files' links were written from `specs/`;
those to the build plan were repaired to its archived path.

| File | Purpose |
|---|---|
| [build-plan.md](build-plan.md) | The v1.4 build plan, v11: nine chunks in three waves, the gates G1 to G7, the release gate. Fully executed |
| [decisions-D734.md](decisions-D734.md) | v1.4 is PL/pgSQL |
| [decisions-D736-D739.md](decisions-D736-D739.md) | The owner's rulings on the research: an optional module, trusted languages, what players may do, short tests |
| [decisions-D756-D758.md](decisions-D756-D758.md) | The recommendations accepted: Fogbank's lists, the exporter query and panel, the option |
| [decisions-D885-D892.md](decisions-D885-D892.md) | The consolidation, and the revision for v1.3 as built |
| [decisions-D900-D903.md](decisions-D900-D903.md) | The approval, O381 and O382, plpgsql_check's pin |
| [decisions-D905-D914.md](decisions-D905-D914.md) | Captures W1 and W2, waves 1 and 2, O383 and O384 |
| [decisions-D916-D917.md](decisions-D916-D917.md) | Capture W3 |
| [decisions-D939-D944.md](decisions-D939-D944.md) | Wave 3's gate and the release gate's rulings |
| [open-questions-resolved.md](open-questions-resolved.md) | The register's section on v1.4: O336 and O381 to O384, all closed |

The ranges leave out the entries that are not v1.4's: D735 (v1.5) and
D904 (`vet-noshow-calls`, outside any version) stay live; D915 and D918
to D938 are v1.4.1's, live since its branch was merged on 2026-12-23
(after this archive); D893
to D899, left to v1.3's release gate, hold no entry.

## Where it now lives

Paths are relative to `specs/`. "MS" is `versions/v1.4/master-spec.md`,
"AM" `versions/v1.4/access-model.md`, "TC"
`versions/v1.4/trap-catalogue.md` and "IF" `versions/v1.4/interfaces.md`,
followed by their section numbers; "notes" is the release notes in
`versions/v1.4/README.md`. "History" marks a process ruling with no
standing content, or a ruling a later one replaced.

| ID | Ruling | Now lives in |
|---|---|---|
| D734 | v1.4 is PL/pgSQL | `versions/README.md`; MS 1 |
| D736 | An optional module; a full scenario later | MS 1, 2, 5.1 |
| D737 | Trusted languages only | MS 2, 5.3 |
| D738 | Players report, edit or create code; checks judge behaviour | MS 8.3, 11.2 |
| D739 | Tests on the short traps only | MS 2, 11.1; TC intro |
| D756 | Fogbank's lists gain `track_functions` and plpgsql_check | MS 9; `versions/v1.1/master-spec.md` status |
| D757 | The exporter query and the Grafana panel | MS 10 |
| D758 | The opt-in, `options: [plpgsql]` | MS 5.2. Its `option_present` part is history, superseded by D901 |
| D885 | v1.4 consolidated | History (process): v1.4's page |
| D886 | plpgsql_check the players' tool, not preloaded | MS 7.1, 7.3, 18; its version by D903, its engines by D902 |
| D887 | The code in the existing domains and purposes, `module_material:` | MS 6.2, 6.3; `formats.md` |
| D888 | v1.2's `run-job` for short tests; version traps to upgrade missions | MS 13 |
| D889 | The `postgres` version after v1.3's; the managed lists beside v1.3's | MS 7.1, 9, 16; AM header |
| D890 | No move or move trap added | MS 13; TC intro, 5; AM 9 |
| D891 | The game assistant reaches no database | MS 3, 8.1, 12; AM 1, 5, 9 |
| D892 | A purpose's module material per part | MS 6.2, 6.3; `formats.md` |
| D900 | v1.4 approved | MS status, 18 |
| D901 | `requires_option: plpgsql`, no new field | MS 5.2, 11.2, 18 |
| D902 | Engine 19 only | MS 5.2, 7.1, 18 |
| D903 | plpgsql_check's pin | MS 7.1, 14; as shipped, 2.12.1, notes |
| D905 | The option, the loader and the player page fixed | IF 1.1–1.4 |
| D906 | The exporter's carrier, `FUNCTION_STATS`, two panels | IF 1.5 |
| D907 | The module material fixed | IF 2.1–2.3 |
| D908 | The two faults' mechanics | IF 2.4 |
| D909 | Enabling plpgsql_check on Fogbank does not preload it | IF 2.5 |
| D910 | The shop's audit triggers on orders only | MS 6.3; IF 2.1 |
| D911 | The definer planting's `TEMPORARY` grant | IF 2.4 |
| D912 | The swallowed-exceptions fault's node and runner | IF 2.4 |
| D913 | A domain's module file has two runners | MS 6.2 |
| D914 | `FUNCTION_STATS` on wherever the panel is seeded | MS 10; IF 1.5 |
| D916 | The GM's module steps, the document's module line, the assistant's texts | IF 3.1, 3.2, 3.4 |
| D917 | The exporter names the customer's database; the fixture has no monitoring | IF 3.2, 3.3 |
| D939 | The definer fault's check and planting run unrecorded | IF 2.4 |
| D940 | The release play's tail floor 20m; the open issues tolerated | IF 3.3. The release gate's part is history: build plan (archived) |
| D941 | The exporter recipe ships untried, and the notes say so | notes "Known limits"; IF 3.2 |
| D942 | PgBouncer 1.26.2, `pgbouncer` 0.1.3 | notes "Brick versions", "Security"; `.tech` |
| D943 | Seven bricks at their next patch version | notes "Brick versions" |
| D944 | The other findings accepted, review by 2027-02-01 | notes "Security"; `.tech` |

Resolved questions, each living where its deciding decision lives:

| Question | Resolved by |
|---|---|
| O336 | D886–D888, D756–D758 (PL-Q1 to PL-Q3 by D737–D739) |
| O381 | D901 |
| O382 | D902 |
| O383 | D914 |
| O384 | D910 |

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v1.4/README.md` | The version's page and release notes | both indexes, the research record |
| `specs/versions/v1.4/master-spec.md`, `access-model.md`, `trap-catalogue.md` | The contract for what v1.4 built, and its companions | `specs/bricks-and-faults.md`, `specs/formats.md`, v1.1's master spec, the indexes |
| `specs/versions/v1.4/interfaces.md` | The captures: names, keys and mechanics the code follows | `.claude/skills/scenario-document/SKILL.md`, the page |
| `specs/versions/v1.4/wave-log.md` | Execution record, live as earlier versions' are | `bricks/postgres/Dockerfile`, ISS-024 to ISS-027, the page |
| `specs/research/plpgsql/` | The closed research record behind the version | the page, the master spec, the indexes |

The wave log's link to the build plan was repaired to the archived path;
its later mentions of the plan are left as written.

## Carried forward

- No open question was v1.4's: its five are closed. Every other
  question stays live in [open-questions.md](../../open-questions.md).
- Open issues, deferred to a later version: ISS-024 to ISS-028.
- **The accepted security findings** (D944) come back for review at the
  next brick rebuild, or by 2027-02-01.
- **The function panel on a customer's database** (D917, D941): the
  first scenario to use the exporter recipe checks it at its setup.
- **The customers' audit trigger** (D910) comes with the first scenario
  that needs it, with its data-register entries.
- **The scheduler and `CALL`** (MS 18): whether it runs `CALL` outside
  an explicit transaction is to be checked before a scenario relies on
  it.
- A full scenario around the module (D736), the tail and real-load
  traps' tests (D739).
