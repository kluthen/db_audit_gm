# skerrow-ferries-cloud: GM notes

Fogbank Cloud's example scenario (spec D625, D643;
[v1.1 master spec](../../../specs/versions/v1.1/master-spec.md) 12).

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

## Where it lives

`tools/tests/test_model.py`'s `test_repo_scenarios_load` loads every
folder under `scenarios/`. The draft waited under `specs/versions/v1.1/`,
out of the loader's reach, until build plan chunk 11 moved it here and
completed it; from that chunk on the test loads it.

## How it was completed (build plan chunk 11)

- **`settle-payments`** (`nodes/settlement/scripts/settle.py`) holds the
  season's payments in memory, one dictionary per payment with the card
  of the provider's response, to check the night's captures for
  duplicates: about 360 MiB at the data's 120 000 payments. Measured on
  the data (scheduler 0.4.0 image, no swap, 2026-12-02): killed out of
  memory at 256 MiB (`std.s`), completed at 512 MiB (`std.m`, `mem.s`)
  with a peak of 356 MiB, in about 3 s. It grows by about 1 MiB a day of
  bookings. The settlement's summary and `booking-app`'s two jobs peak
  at about 21 MiB.
- **The settlements' history** in the data: every night since the move,
  but the weekend nights of the last four weeks and every night of the
  last three, which the job did not finish.
- **`bookings`' parameter set** uses `shared_buffers = {memory}/8`
  (256MB at `mem.l`, 128MB at `mem.m`): the brick's envelope stops at
  256MB, and the loader holds every value of the set, at the type, inside
  it (master spec 10.4).
- **`bookings`' seed** carries the brick's file logging
  (`logging_collector = on`, master spec 7.6) and no
  `shared_preload_libraries`: f5's pending value is the only one.
- **The data's size**: `ferries` on `bookings` is about 270 MB (the card
  provider's responses, about 1.6 kB each), `old-bookings`' about 30 MB.

## Missing items (the scenario-format skill's flag list)

None.
