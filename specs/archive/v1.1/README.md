# v1.1 — archive

Status: archived 2026-12-23, on the owner's word ("archive older
versions"). v1.1, Fogbank Cloud, was released on 2026-12-07 together
with v1.2, one release after one joint test (D823, D833, archived with
[v1.2](../v1.2/README.md)): `main` `60bad1f8`, published from `dev`
`5c698b7a`, tagged `v1.1` and `v1.2`, pushed. Live summary: the
[v1.1 page](../../versions/v1.1/README.md) and its release notes, the
[v1.1 master spec](../../versions/v1.1/master-spec.md) and its
[access model](../../versions/v1.1/access-model.md).

## Archived files

Kept verbatim; never edited after this pass. The four drafts keep their
names and depth (`specs/versions/v1.1/` to `specs/archive/v1.1/`) and
link to each other here; their links to `master-spec.md` no longer
resolve, as their notices say. The decision and question files' links
were written from `specs/`; those to the drafts were repaired to their
archived paths. **The build plan is not here**: it is left in place
(below).

| File | Purpose |
|---|---|
| [fogbank-cloud.md](fogbank-cloud.md) | Draft: the provider, its types, resizes and usage |
| [fogbank-managed-db.md](fogbank-managed-db.md) | Draft: the managed database |
| [fogbank-console.md](fogbank-console.md) | Draft: the console, the CLI, pricing and the budget page |
| [fogbank-formats.md](fogbank-formats.md) | Draft: formats, checks, faults and bricks |
| [decisions-D625-D629.md](decisions-D625-D629.md) | Fogbank Cloud opened: the cut, the name, real figures, pricing |
| [decisions-D631-D643.md](decisions-D631-D643.md) | The drafts' twelve questions answered; its own version |
| [decisions-D678.md](decisions-D678.md) | The approval |
| [decisions-D680-D694.md](decisions-D680-D694.md) | Wave 1: the generic request machinery, security, the managed mode |
| [decisions-D699-D710.md](decisions-D699-D710.md) | Capture W2 and wave 2's notes |
| [decisions-D712-D724.md](decisions-D712-D724.md) | Wave 3: the GM's requests, capture W3, servers with no swap |
| [decisions-D727-D733.md](decisions-D727-D733.md) | The request limits, capture W4, the example |
| [decisions-D751-D755.md](decisions-D751-D755.md) | G5's second attempt |
| [decisions-D760-D765.md](decisions-D760-D765.md) | G5's third attempt, and G5 cleared |
| [open-questions-resolved.md](open-questions-resolved.md) | O314 to O325, O330 and O331, all closed |

The ranges leave out the entries that are not v1.1's: D644 to D673,
D677 and D679 (v1.2), D674 to D676 (v1.0), D726 (live, below), D734 to
D750 and D756 to D759 (v1.4, v1.5 and v1.6). D630, D695 to D698 and D711
were reserved and never used; D725 holds no entry.

## Where it now lives

Paths are relative to `specs/`. "MS" is `versions/v1.1/master-spec.md`,
"AM" `versions/v1.1/access-model.md`, "IF"
`versions/v1.1/fogbank-interfaces.md` and "BP"
`versions/v1.1/build-plan.md`, followed by their sections. "History"
marks a process ruling with no standing content, or a ruling a later one
replaced.

| ID | Ruling | Now lives in |
|---|---|---|
| D625 | Fogbank Cloud is built in v1.0, after the junior week | MS 1, 6.1. Its placement in v1.0 is history, amended by D643 |
| D626 | The cut includes the managed database | MS 7; AM |
| D627 | The provider is Fogbank Cloud | MS 4 |
| D628 | Real figures, on AWS's principles, not a copy of AWS | MS 6.3, 6.4 |
| D629 | Pricing, and a budget page in the console | MS 9 |
| D631 | The types' names and wording as proposed | MS 6.3 |
| D632 | The price list and the scoring of cost findings as proposed | MS 9.1, 9.5 |
| D633 | The billing period is the game month holding the hand-over, and the bill is computed, never sampled | MS 9.2 |
| D634 | No automatic advice on the budget page | MS 9.4 |
| D635 | In a fake-aged game the use figures read "use since the tail's start" | MS 6.9 |
| D636 | The console's forms and the CLI both, the CLI built first, one request spool | MS 8.3–8.5 |
| D637 | Opt-in per scenario; never the bastion nor a third party's node; report-only servers read-only; hosts as zones | MS 6.5, 6.6 |
| D638 | Resizes apply now, no maintenance window; player-caused downtime noted, not penalised | MS 6.8, 9.5 |
| D639 | The managed database's details: `admin`, the allowlist, the modifiable lists, extensions, logs | MS 7.3–7.7 |
| D640 | Use figures from the provider's cgroup sampling only | MS 6.10 |
| D641 | Out of the first cut: burst, storage cap and I/O classes, maintenance windows, server lifecycle, networking | MS 2 |
| D642 | The assistant runs the CLI's read verbs, never a write verb; a Fogbank node is a "server" | MS 4, 8.6 |
| D643 | Fogbank Cloud is v1.1, its own version, after v1.0; v1.0 ships without it | `versions/v1.1/README.md`; `versions/README.md` |
| D678 | v1.1's master spec, access model and build plan approved as written | History (process): BP gates; MS status |
| D680 | v1.1 builds its request machinery generically, one kind built | MS 8.5; BP v2 (W2, chunks 5, 7, 8) |
| D681 | D648's exposure class applies from v1.1's dependency checks on | BP ("Read first", G4) |
| D682 | pgBadger's Perl XS dependencies accepted until a Debian fix or 2027-02-01 | MS 11; BP G4 |
| D683 | `fcgiwrap` runs as `www-data`, never root | MS 8.3, 8.5; AM 8; BP chunk 8 |
| D684 | `sudo` on the bastion: `NOPASSWD` lines for the wrappers only | MS 8.5; AM 8; BP chunk 8 |
| D685 | The console and the panel on the open front, not behind the tools password | MS 7.2, 8.1; AM 3, 5, 9; `planes-and-access.md` |
| D686 | O329 closed: the bastion's reach accepted on the trust line | `planes-and-access.md` "Credentials and the way in"; `versions/v1.0/README.md` "Access at the release" |
| D687 | The bill's formulas stand; the example's forecast | MS 12, 14 item 7; BP measurements; the example's `gm/notes.md` |
| D688 | `fogbank_admin_password` only in a game with a `managed-db` server | MS 7.2, 11; BP chunks 4, 6, W2 |
| D689 | `pg_cron` off the extension allowlist in v1.1 | MS 7.2, 7.4, 7.5, 7.8, 14 item 5; BP chunk 7 |
| D690 | `cron.enable_superuser_jobs` never modifiable | MS 7.4; BP chunk 7 (`model.py`'s `NEVER_MODIFIABLE`) |
| D691 | `load-data` makes `admin` own the application databases | MS 7.2; AM 3; BP chunk 7; the example's background |
| D692 | A managed server's roles checked at `load-data` | MS 7.2; BP chunk 7 |
| D693 | `admin` taking the GM's two reserved slots is a known limit of v1.1 | MS 7.3 |
| D694 | The fill's settings on a managed server, as GM-marked lines of the provider's include | MS 6.9; BP chunk 7, G6 |
| D699 | The bastion's initial state is the state file itself | IF 2, 4.1 |
| D700 | The GM's requests go through a GM-side spool | IF 6.1, 6.2, 7; BP chunk 5 |
| D701 | The action registry is two tables, `ACTIONS` (verbs) and `HOOKS` (moments) | IF 7; BP chunks 5, 7 |
| D702 | A request is never applied twice | IF 6.2, 6.3 |
| D703 | κ = 1 for the rest of v1.1 | History (process): BP waves and workflow deltas |
| D704 | A game restart sets the usage file aside with the events file | MS 6.9; IF 5.2, 5.3; BP chunk 9 |
| D705 | `gmctl provider` as built: refused while the loop is down, no GM `reboot` | MS 6.11, 8.5 |
| D706 | The provider's unit as built | MS 6.11 |
| D707 | Events and messages as built | IF 5.1, 6.3, 7; BP chunk 8 |
| D708 | The console as built: status changes among the events | MS 8.2 |
| D709 | The bastion's `brick.yaml` gets no `report_tools` | `bricks/postgres/brick.yaml` `report_tools`, the bastion declaring none; the format is unchanged |
| D710 | The rollback timeout stays 120 s, and a resize's downtime is about 9 s | MS 6.8, 19; BP measurements |
| D712 | The GM's requests look like the customer's own | MS 6.11, 8.1, 8.2; IF 4.1, 5.1, 7; BP chunks 7, 8, 10 |
| D713 | No `systemd` on the bastion, by naming `systemd-standalone-sysusers` in its install | MS 8.3; BP chunk 8 |
| D714 | A provider fault's sealed check gets figures, not the provider's files | MS 10.3; IF §10.1, 10.2; BP chunk 9 |
| D715 | The capacity check runs where the job runs, through `sealed_check.on` | MS 10.3; IF §10.4, 10.6; BP chunks 9, 11 |
| D716 | Types compare by CPU and memory, and the oversized check waits for one closed hour at the new type | MS 10.2, 10.5; IF §10.3, 10.5 |
| D717 | The capacity signature needs no new history kind | MS 10.5; IF §10.7 |
| D718 | A server has no swap | MS 6.3, 6.8, 6.9, 12; its mechanism amended by D724 |
| D719 | A fake game refuses a `managed-db` server that archives or preloads `pg_cron` | MS 6.9; BP chunk 12 |
| D720 | 7.6 lists files only when the seed turns file logging on | MS 7.6, 12; BP chunk 11 |
| D721 | The console's and the CLI's forms, refresh and exits as built | MS 8.3, 8.4 |
| D722 | `capacity-undersized-server` fixes its job at 02:00 | MS 10.5, 12, 19; BP chunk 11 |
| D723 | The capacity fault's `runner` stays checked against `applies_to` only (W3 §10.6 as written); its check tests the runner first | IF §10.4; BP chunk 12 |
| D724 | A server's swap is set through the Engine API, gmctl's one direct call | IF §11; MS 6.9; BP chunk 12 |
| D727 | The request limits are one game option | MS 8.7, 14 item 13; AM 7; IF §13 |
| D728 | Chunk 13 inserted into wave 4, first | History (process): BP chunk 13, waves |
| D729 | Capture W4, the scenario document's Fogbank Cloud section | IF §12; BP chunks 10, 11 |
| D730 | The example as built stands: `settlement`'s job, `f1`, `f4` | MS 12; BP chunk 11 |
| D731 | `bookings`' `shared_buffers` is `{memory}/8` | MS 6.8, 10.1, 12, 19 |
| D732 | The example's measured figures are measured at wave 4's gate, before G5 | BP measurements, G5; MS 12 |
| D733 | The template's Fogbank lines are the snippet's output | IF §12.3, §12.4 |
| D751 | A server's storage use is its volume's own bytes | MS 6.4, 6.10; IF §4.5 |
| D752 | `f1` stays in the short play through `--test-hand-run` | MS 19; BP gate fixes |
| D753 | A fill's own refusal inside a script fails the fill | MS 6.9; its scheduler side built by v1.2 (D773, D787) |
| D754 | The capacity fault's job is left out of the fill | MS 6.9, 10.5 |
| D755 | `f3`'s and `f4`'s `shows` become bounds now | BP gate fixes |
| D760 | A new game's `fit` sets the previous game's provider files aside | MS 6.9; IF §5.2 |
| D761 | The capacity fault is fixed by a change to the job as well as by a resize | MS 10.5; IF §10.4 |
| D762 | The example's key follows what G5 read | BP fix 3 |
| D763 | The WAL padding's figures stand, no change | BP measurements |
| D764 | A finished change refreshes a managed server's parameter state in the same round | BP fixes 4, 5 |
| D765 | G5 is cleared by its third attempt | History (process): BP G5 |

Resolved questions, each living where its deciding decision lives:

| Question | Resolved by |
|---|---|
| O130 | D625; its entry left the register at the ruling |
| O314 to O325 | D631 to D642, in the same order |
| O330 | D694 |
| O331 | D712 |

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v1.1/README.md` | The version's page and release notes | both indexes |
| `specs/versions/v1.1/master-spec.md`, `access-model.md` | The contract for Fogbank Cloud, and who may do what with it | `specs/planes-and-access.md`, v1.2's, v1.3's and v1.4's documents, the code |
| `specs/versions/v1.1/build-plan.md` | The build plan, v17, fully executed; provenance of the format's Fogbank keys | `.claude/skills/scenario-format/SKILL.md` and its templates `answer-key.yaml`, `fault.yaml` and `scenario.yaml` |
| `specs/versions/v1.1/fogbank-interfaces.md` | The captures: names, keys and files the code follows | `bricks/bastion/`, `tools/gm/provider.py`, two skills, ISS-021 |
| `specs/versions/v1.1/wave-log.md` | Execution record, live as earlier versions' are | `bricks/postgres/docs/gm.md`, ISS-012, ISS-013 |

The wave log's and the build plan's mentions of the four drafts are left
as written.

## Carried forward

- **D726** (2026-11-28, the owner) stays live: `dev` is pushed as well
  as `main`, only on the owner's word. It is a standing rule on
  publishing, not v1.1's.
- **O335** (a managed server's knob envelope and its type) and **O355**
  (the put-back reload and checks judging runs) stay in the
  [register](../../open-questions.md).
- Open issues from its build: ISS-012, ISS-013.
- **pgBadger's Perl XS dependencies** (D682) and the other acceptances
  in `.tech` come back for review by 2027-02-01.
- The provider's later dimensions (D641): `versions/README.md`.
