# Issue: aldermoor-centre has no fake aging measured figures, so a fake game of it is refused

**ID:** `ISS-011_20261122_aldermoor_no_fake_aging_figures`
**Ref:** `ISS-011`
**Date:** 2026-11-22
**Severity:** Low
**Status:** In Progress
**Target:** later, before aldermoor-centre is next played fake (not this week: it is not one of the junior week's scenarios)
**Component:** `scenarios/aldermoor-centre/nodes/`
**Affects:** `tools/gm/fill.py` (`gmctl fill`), `tools/gm/cleanrestart.py` (`gmctl clean-restart`), `scenarios/aldermoor-centre/README.md` ("Fake aging", "Measured figures"), `tools/fake_aging/calibration/`
**Seen on:** dev a83bba9; `scenarios/aldermoor-centre/README.md:1765-1776`, regenerated 2026-11-22 (ISS-009's fix, bd4f8a5)
**Reported by:** found while coding (ISS-009's regeneration showed it); the owner asked for it to be worked on, 2026-11-22

---

## Summary

The monitoring clinic (aldermoor-centre) has none of fake aging's measured
figures. None of its seven scheduler nodes has `service-times.yaml`, and none
of its four primaries has `wal-rate.yaml`. A fake (quick) game of it is
refused at `gmctl fill` and at `gmctl clean-restart`. It can only be played
real-aged. Nothing is wrong today, because the scenario has only been played
real. But the GM cannot pick the quick mode for it when an evening runs short.

---

## What happens

### Expected

A scenario played fake has, beside each node's seed files, the measured
figures formats.md "Fake aging's measured figures" requires (D534):
- `service-times.yaml` on each scheduler whose keys the fill runs;
- `wal-rate.yaml` on each primary `postgres` node.

Each figure is measured in a short real run and recorded under
`tools/fake_aging/calibration/`.

### Observed

The scenario document's "Measured figures" line lists every file as
missing:
- `service-times.yaml` for `pms`, `lis`, `ward`, `equipment`, `interfaces`,
  `backoffice`, `partners-backend`;
- `wal-rate.yaml` for `records`, `lab`, `machines`, `partners-db`.

`tools/fake_aging/calibration/` has no aldermoor-centre file. Only the shop
and the campaign are calibrated (v0.6).

### How to reproduce

1. `scenarios/aldermoor-centre/README.md`, section "Fake aging", the
   "Measured figures" bullet.
2. `ls scenarios/aldermoor-centre/nodes/*/service-times.yaml
   scenarios/aldermoor-centre/nodes/*/wal-rate.yaml` finds no file.
3. Setting up a fake game of it would stop at `gmctl fill`, which names
   the first key without a figure (guessed from formats.md; not run).

---

## Cause

**Confirmed:** v0.6 calibrated only the shop and the campaign (D534, D578).
The clinic was never measured.

### Where this pattern exists today

fernway-clinics-monitoring and bookshop-new-server have no measured
figures either. They are static or not aged, so they don't need them.
Any new scenario played fake needs its own figures, or a copy with a
`source:` naming the original measurement when its node files are unchanged.
The junior week's Thursday option is in that case: it reuses the shop domain.

---

## Spec and intent

- Specs and decisions: formats.md "Fake aging's measured figures" (D534,
  D578); the scenario document's "Measured figures" line (D619, ISS-009).
- Intent records: none recorded.
- Verdict: neither a code bug nor a spec gap. It is missing scenario data,
  which the format already defines.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Low: met only if the GM picks a quick game of the clinic |
| Impact | Low: the setup refuses before doing anything; the game can still be aged real |
| Detectability | High: the scenario document says it, and the tools refuse naming the file |
| Current mitigation | the clinic is played real-aged |

---

## Recommended fix

**Short term:** none needed. The scenario document already says the files
are missing, so the GM doesn't pick the quick mode.

**Medium term:** run a short real run of aldermoor-centre and record each
figure with `tools/fake_aging/calibrate.py --record keys-<node>` and
`--record wal-<node>` (one file each under `tools/fake_aging/calibration/`).
Then write the eleven files, each opening with `source:`.
- Docker-heavy, under `flock /tmp/dbagm-docker.lock`.
- Run it in a window that overlaps no live game or aging, so after the
  junior week (2026-11-23 to 27).
- Report-only nodes are timed from their own runs or with psql, as the
  campaign's `bi` was (D578).

**Long term:** none planned.

**Test:** the scenario document's "Measured figures" line reads "present" for
all eleven files, and a short fake game of the clinic sets up
(`tools/tests/smoke-fake-aging.sh`, under 30 minutes).

---

## Extra data

### Progress, 2026-12-21: WAL rates written, service times still short

The real-aging test of purpose vet-noshow-calls (`aldermoor-cosk46`, dev
bdf1217f, playground `noshow-real`, T0 2026-12-19T12:11:22Z, torn down
2026-12-20T07:15Z) recorded eleven files under
`tools/fake_aging/calibration/`
(`aldermoor-centre-keys-<node>-20261219T2315Z.txt`, `-2316Z` for
partners-backend, and `aldermoor-centre-wal-<node>-20261219T2336Z.txt`).

- **WAL rates: done.** The four `nodes/<node>/wal-rate.yaml` (records
  5090282, lab 1053365, machines 2856497, partners-db 776317 bytes an
  hour) are written from a single 20-minute window, 23:15 to 23:36Z (09:15
  to 09:36 company time, a Sunday). They are not scaled to the day's mean
  as skerrow-ferries-cloud's are, and each `source:` says so.
- **Service times: not written.** The key records cover only the load's
  first 63 minutes (`--since` T0 `--until` 13:15Z), so most keys that run
  at set hours or rarely had no call. `gmctl fill` needs 155 keys over the
  seven nodes; 65 are measured. A partial file would make the scenario
  document read "present" while fill still refuses, so none is written:

  | node | keys fill needs | measured | missing |
  |---|---|---|---|
  | pms | 48 | 9 | 39 |
  | lis | 19 | 9 | 10 |
  | ward | 6 | 3 | 3 (`ward.care`, `ward.disinfect`, `ward.feed`) |
  | equipment | 24 | 13 | 11 |
  | interfaces | 22 | 18 | 4 (`archive.ship`, `exchanges.chase`, `messages.reminders`, `send-outs.send`) |
  | backoffice | 16 | 0 | 16 (jobs only: `noshow.*`, `meds.*`, `amu.*`, `charges.*`, `figures.*`, `worktime.*`, `notify.copy`) |
  | partners-backend | 21 | 13 | 8 |

  The missing names per node come from `fill.schedule_keys` (the node's
  `schedule.yaml` and `jobs.yaml`) set against each record's
  "service-times.yaml keys" block.

What remains: a real run whose key window covers a whole company day,
`calibrate.py keys --since T0` with no early `--until`, recorded before
teardown. Then backoffice's jobs, moved into the window as skerrow's
settlement jobs were (run A), or timed with psql (D578). Then the seven
`service-times.yaml` files, and the short fake game of the Test entry.

---

## References

- `scenarios/aldermoor-centre/README.md:1765-1776`
- `specs/formats.md` "Fake aging's measured figures" (lines 471-511 at a83bba9)
- `tools/fake_aging/calibrate.py`, `tools/fake_aging/calibration/`
- ISS-009 (resolved, ef2dd9b), ISS-010

---

## Change log

- **2026-11-22**: filed.
- **2026-12-21**: In Progress. The 2026-12-19 real-aging test's records
  are committed, along with the four `wal-rate.yaml` files and the scenario
  document's "Measured figures" line. The seven `service-times.yaml` files
  are not written: only 65 of the 155 keys fill needs were measured (see
  "Progress").
