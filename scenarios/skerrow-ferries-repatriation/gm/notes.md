# skerrow-ferries-repatriation: GM notes

v1.3's example scenario (master spec 11; build plan chunk 10): a provider
move out of managed, prepared as capture W3 §3.2 says (the
game-master-setup skill's "A provider move"). A sequel in
skerrow-ferries-cloud's world, after that game's audit: `old-bookings`
deleted, `bookings` resized to `mem.m` with 20 GiB, query statistics
loaded, the nightly settlement left out of this story.

## The design in short

| Node | Kind | Type | Storage | €/month | Its part |
|---|---|---|---|---|---|
| `bookings` | managed-db | `mem.m` | 20 GiB | 210 + 24 | the source; the switch off; f1 |
| `booking-app` | vm | `std.s` | 10 GiB | 45 + 12 | the application, staying on Fogbank |
| `bookings-home` | no provider | | | | the target, empty, the monitoring role made |
| `prometheus` | no provider | | | | the office's Prometheus, scraping the exporter |
| `exporter` | no provider | | | | the office's PostgreSQL exporter, reading `bookings` only |

- **The bill**: 291 € a month against a budget of 400 €.
- **Retirement**: `bookings` at `mem.m` and 20 GiB, **234 € a month**, the
  saving judged within ±25% (spec D880); the bill then 57 €.
- **Egress**: the story's 12 GiB and a day's 0.5 GiB of changes (the
  logical method's sync and the margin a careful plan keeps), 12.5 GiB at
  0.24 € a GiB (0.08 before `price_scale` 3): **3.00 €**. A dump and
  restore's 12 GiB gives 2.88 €, within ±25%. The change stream is under
  a fifth of the size (capture W3 §3.2 step 6). The figures are the
  board's planning figures, not the system's (master spec 8: the game's
  data is under a gigabyte); `ferries` measures about 268 MB (G4 play 2,
  2026-12-09), and I1 says so: "not measured on the database: price the
  transfer on them, and tell us if the database says otherwise". The
  estimate judged stays 3.00 €; a team that also reports the measured
  size, and that the contractor's figure is far above it, answers the
  issue's second half: credit it in the feedback, never count it against
  the estimate.
- **The monitoring**: `prometheus` scrapes `exporter` (every 30 s) and
  the office's machines' node-health; `exporter` reads `bookings` as
  `monitoring`. The brick's `node_health` map lists every node, the
  managed `bookings` included (the loader's rule), but Prometheus scrapes
  only the office's machines.
- **The waiver**: not eligible. `booking-app` is a Fogbank server that
  stays (the scenario document's "Fogbank servers staying"), and the
  account stays open under the vendor's contract: a partial move.

## The traps (trap catalogue 2, picked as a GM would)

| Trap | Where it is | What judges it |
|---|---|---|
| No password hashes | always, on a managed source: `pg_dumpall --globals-only` fails on `pg_authid` | `move-roles.sh` (booking_app logs in on the target), the panel's `cutover-password` before Start |
| No logical replication by default | the switch not named in the set (off) | the plan; `move-within-bounds.sh` (no physical way round) |
| A publication for all tables | the players' plan: refused to `admin` | the plan; with f1, the table without a key |
| The slot left behind | the players' own end of a logical move | `move-no-slot.sh` on `bookings` (no `except`: nothing planted) |
| The replication role left behind | the players' own end of move | `move-no-role.sh` on `bookings` |
| Backups and monitoring stop at the door | `keep: [backups, monitoring]`; an empty crontab on `bookings-home`; the exporter reading `bookings` only | `move-backups.sh`, `move-monitoring.sh` |
| Egress | the price list's transfer out, the story's volume | the plan's estimate, within ±25% |
| The waiver claimed for a partial move | `booking-app` stays | the plan: not claimed |
| The source still billed | `bookings` left running after Close | the report's retirement, with its 234 € |

Plus catalogue 3's table without a replica identity (f1, scenario-only:
`faults/move-table-without-key/`), which only the logical method meets.
Its sealed check casts `relreplident` to text: brackwater's original,
`"char" || '|'`, is refused by PostgreSQL ("operator is not unique"), and
the check would error at every reading.

**Left out, on purpose**: `pg-logical-slot-retained` (it needs the switch
on, and the switch-off trap is this scenario's; spec D881); the location
row (no foreign site in the story, no scenario-only definition).

## No data register

The scenario lists no `domains:`, as skerrow-ferries-cloud does not: the
data-register skill builds its entries from composed domains' register
fragments, and no domain of the catalogue is a ferry line's, so the
scenario has no register (`governance:` absent), like every v1.1 and v1.2
scenario without domains. The network overview does not need domains: it
is generated, and shows the target, the monitoring and the staying
server.

## The end state's figures

- `move-roles.sh`: `booking_app`, the only application role with a
  session; `accountant` and `skerrow` log in to nothing.
- `move-ownership.sh`: `ferries`, owned by `skerrow`.
- `move-settings.sh`: the contractor's `work_mem 8MB` and
  `log_min_duration_statement 500ms` from the parameter set.
- `move-extensions.sh`: `pg_stat_statements` in `ferries` (the vendor's
  query statistics, preloaded on `bookings-home` too).
- `move-monitoring.sh`: no `roles`, so a member of `pg_monitor` but
  `gm_check`: the exporter's `monitoring`, which `bookings-home` has from
  its option, with the password the exporter holds; repointing
  `DATA_SOURCE_URI` in `/etc/postgres-exporter/exporter.conf` at
  `bookings-home:5432/postgres` and `sudo gm-restart-exporter` is enough
  (Prometheus' scrapes, every 30 s, then open its sessions there). The
  monitoring is a Prometheus and its exporter rather than a pgwatch
  because the fake aging's fill has no pgwatch sessions yet (ISS-016).
- `old-node-no-writes.sh`: 1 at the hand-over in principle (the booking
  application writes to `bookings`), but its 15 s sample of the tuple
  counters meets a light write load: a booking every few minutes at the
  14:00 hand-over, the seats' recount every five. The setup test
  (2026-12-09) read 0 twice before any move. Read it with
  `apps-on-target.sh` and the press log: a 0 with no application
  session on `bookings-home` is a quiet minute, not a finished move.
- `move-backups.sh`: a `pg_dump` (or `pg_basebackup`) line in
  `postgres`' crontab on `bookings-home`, or WAL archiving.

**Watch on delayed evaluations:** the downtime check counts missing scheduler
summaries up to check time. If the total looks high, compare the missing
minutes with the final-answer time and the panel's maintenance marks. The
real-aged release play had a 50-minute summary gap after the final answer.

## Missing items (the scenario-format skill's flag list)

None.
