# Issue: a scenario or fixture played under a throwaway game id needs a hand-edited copy

**ID:** `ISS-018_20261209_throwaway_game_id_needs_hand_edited_copy`
**Ref:** `ISS-018`
**Date:** 2026-12-09
**Severity:** Low
**Status:** Open
**Component:** `tools/gmctl`
**Affects:** `tools/gm/model.py` (the answer key's `scenario.id` against `scenario.yaml`'s `id`, line ~2580), the network overview's `generated_from:` digests, the game-master-setup skill; every test game set up under an id other than the scenario's (the gates' `v13test-*` games)
**Seen on:** armenelos; v1.3-w3 G4 play 1 (`fixture-move-in`) and play 2 (`skerrow-ferries-repatriation`)
**Reported by:** the GMs of both G4 plays, v1.3 wave 3 gate

---

## Summary

To set a test game up under a throwaway game id, the GM copies the
scenario or fixture and renames it. That needs `id:` in `scenario.yaml`
**and** `scenario.id` in `gm/answer-key.yaml` changed, and it leaves the
network overview stale, since `scenario.yaml` is one of its digested
inputs. `fit` refuses a copy with only the first changed ("scenario.id
... differs from scenario.yaml's"), and no skill or help text says that
both must change or that the overview must then be regenerated. At both
G4 plays the GM hand-edited a copy to get there.

## Fix direction

A `gmctl` option that sets the game id at deploy (for instance `fit
--game-id <id>`), keeping the scenario folder as it is; or a copy-as
command that writes the copy with both ids rewritten and the overview
regenerated. The game-master-setup skill then names it for test games.
