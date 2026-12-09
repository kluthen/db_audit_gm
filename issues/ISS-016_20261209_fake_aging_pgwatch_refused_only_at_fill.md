# Issue: a fake-aged scenario with a pgwatch node passes render and its document, then fill refuses it

**ID:** `ISS-016_20261209_fake_aging_pgwatch_refused_only_at_fill`
**Ref:** `ISS-016`
**Date:** 2026-12-09
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/fill.py`
**Affects:** `gmctl render --aging fake`, the scenario document's fake-aging section, `gmctl fill`
**Seen on:** armenelos; v1.3-w3, chunk 10's throwaway setup of `skerrow-ferries-repatriation`
**Reported by:** chunk 10's owner (coding-leader), v1.3 wave 3

---

## Summary

`gmctl fill` refuses a scenario with a pgwatch node ("its sessions in the
fill are later (the clinic's fake aging)", `tools/gm/fill.py:628`), while
`render --aging fake` accepted it and the scenario document's fake-aging
section said "refused: none". The refusal comes after fit, render, deploy
and load-data, so the GM learns it well into setup.

## Fix direction

Make the loader (or `render` and the scenario document) refuse what `fill`
refuses, so the GM learns it at design time; or lift the refusal (deploy
already holds pgwatch at zero replicas until the clean restart; the open
question is pgwatch's measurements before the restart, which have no
history import, unlike Prometheus).
