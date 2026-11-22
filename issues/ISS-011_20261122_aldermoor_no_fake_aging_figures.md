# Issue: aldermoor-centre has no fake aging measured figures, so a fake game of it is refused

**ID:** `ISS-011_20261122_aldermoor_no_fake_aging_figures`
**Ref:** `ISS-011`
**Date:** 2026-11-22
**Severity:** Low
**Status:** Open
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

None.

---

## References

- `scenarios/aldermoor-centre/README.md:1765-1776`
- `specs/formats.md` "Fake aging's measured figures" (lines 471-511 at a83bba9)
- `tools/fake_aging/calibrate.py`, `tools/fake_aging/calibration/`
- ISS-009 (resolved, ef2dd9b), ISS-010

---

## Change log

- **2026-11-22**: filed.
