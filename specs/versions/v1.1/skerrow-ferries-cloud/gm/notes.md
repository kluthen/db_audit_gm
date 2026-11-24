# skerrow-ferries-cloud: GM notes

Fogbank Cloud's example scenario (spec D625, D643;
[v1.1 master spec](../../master-spec.md) 12).
**Not deployable until Fogbank is built.**

## The design in short

| Server | Kind | Type | Storage | €/month | What it plants |
|---|---|---|---|---|---|
| `bookings` | managed-db | `mem.l` | 200 GiB | 420 + 240 | f3 oversized, f4 over-allocated, f5 pending reboot |
| `old-bookings` | vm | `std.l` | 50 GiB | 180 + 60 | f2 idle |
| `booking-app` | vm | `std.s` | 10 GiB | 45 + 12 | nothing: the load the use figures need |
| `settlement` | vm | `std.s` | 10 GiB | 45 + 12 | f1 undersized |

The bastion is not a server.

- **The bill:** 1 014 € a month against a budget of 850 €.
- **The forecast at hand-over:** 1 000.11 €, as master spec 9.3
  computes it: the spend to date, 786.20 € (566 hours of November to
  the 24th at 14:00), plus the hourly rate, 1 014 € / 730 h, to the
  month's end (154 hours); not the monthly 1 014 €, November having
  720 hours (spec D687). The budget page reads "over".
- **After the expected changes:** 1 014 − 240 (f2) − 210 (f3) − 216
  (f4) + 45 (f1) = **393 €**.
- **The three wastes:**
  - f2: 240 €, 24% of the bill;
  - f3: 210 €, 21%;
  - f4: 216 €, 21%.

  Each sits within the price rule's 10 to 30% (O315).

**What it exercises:**

- the console's every page, and the budget page above all;
- a resize (f1, maybe f3);
- a reboot (f5);
- a managed database read as its master user, with no shell;
- a pending static setting;
- the interaction of a resize with a pending reboot (f3 and f5);
- a `vm` database next to a managed one (`old-bookings` keeps `dba` and
  SSH).

## Where this draft lives

`tools/tests/test_model.py`'s `test_repo_scenarios_load` loads every
folder under `scenarios/`. Under `scenarios/`, this draft failed it
("incomplete: 29 missing item(s)"), as flag-and-refuse intends. So it
waits here, under `specs/versions/v1.1/`, out of the loader's reach.
The spec branch then merges into `dev` whole and green. Build plan chunk
12 moves the draft to `scenarios/skerrow-ferries-cloud/` and completes
it, and from that chunk on the test loads it.

## Missing items (the scenario-format skill's flag list)

The loader would refuse this scenario today. Every item stays missing
until Fogbank's build, and none is guessed here.

- **The format's provider fields:**
  - `provider:` at the scenario's top and on nodes;
  - `expected_types` and `saving` in the answer key;
  - the `console:<page>` evidence location;
  - all in the v1.1 master spec 10.1 and 10.2, and not yet in the
    templates or `model.py`.
- **Bricks not built:** `postgres` 0.6.0 (the managed mode) and
  `bastion` 0.9.0 (the console, the CLI, pgBadger).
- **Faults not in the catalogue:** `capacity-undersized-server`,
  `cost-idle-server`, `cost-oversized-server`,
  `cost-storage-over-allocated` and `managed-pending-reboot`, each
  0.1.0 (master spec 10.5). Their `fixed.sh` scripts, cited in
  the answer key, don't exist.
- **The starter pack:** `player/README.md`, `player/story.md`,
  `player/issues.md`. The README names the settlement's job
  `settle-payments` as one the players may move, to verify f1's fix.
- **Node files:**
  - `nodes/bookings/` and `nodes/old-bookings/` (`postgresql.conf`,
    `pg_hba.conf`; the managed one in the provider's form);
  - `nodes/booking-app/` (`queries.yaml`, `jobs.yaml`,
    `schedule.yaml`);
  - `nodes/settlement/` (`queries.yaml`, `scripts/`, `jobs.yaml`,
    `schedule.yaml`). Its script `settle-payments` loads the night's
    payments into memory, sized so a busy night passes 256 MiB and stays
    well under 512 MiB.
- **Data files:** `data/bookings.sql` and `data/old-bookings.sql`.
- **Settled:** a `transformer` node needs no purpose. The loader
  checks that role only as a purpose's part (`PART_ROLES` in
  `tools/gm/model.py`), so `settlement` keeps it.
- **Generated, later:** `README.md` (scenario-document). No data
  register and no network overview: the scenario lists no `domains:`.
- **Fake aging:** each new fault's `aging.fake` decides whether a fake
  game may plant it. f1 needs the night's run in the real tail, or a
  `supported` signature.
