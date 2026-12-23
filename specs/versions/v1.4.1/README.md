# v1.4.1 — Adding a version of a tool

Status: **[master spec](master-spec.md) approved 2026-12-22 (D933); the
[build plan](build-plan.md) approved the same day (D937)**. Written on
branch `v1.4.1-spec` and merged into `dev` on 2026-12-23. v1.4 is released
(`main` `30ba0add`, tag `v1.4`); the build plan was re-read against `dev`
as released the same day, at `59ed2913` (D948), which cleared G1. Wave 1
started that day, its capture recorded (D949–D951).

**Register IDs**: D915, D918–D938, D948–D961, O386–O398, O402; none was
renumbered at the merge.

## The goal (the owner, D924)

> "really the major objective for this version is to streamline 'adding a
> version' to a brick."

## The owner's answers (2026-12-21 and 22)

The readings of the first eight were confirmed on 2026-12-22 (D927);
D919's was then replaced by D929.

| Question | The owner's words | Reading |
|---|---|---|
| O387, D918 | "security within the game isn't much of an issue: the game by itself isn't exposed to internet and is temporary." | Any version of any brick may be added, tools reached through the web front included |
| O388, D919, D929 | "maybe we should push request to gather new versions later."; then "when a new version is being added to our system, it get filed appropriately in the repos, and eventually pushed with a merge request. (if we're doing it ourselves, it'll simply land in the dev to be published into main later)" | An added version is a tracked file of the brick. The command commits it; nothing is sent without the person's word ("yes that's exactly what i meant") |
| O389, D920 | "we won't add new version in this setup except ... tooling adapted to pg13 if that's not already done." | No new version shipped, except the tool versions 13 lacks ([proof.md](proof.md#tools-on-postgresql-13)) |
| O390, D921 | "if the tool isn't adaptable to the db version then it can't be proposed." Handwritten substitutes: "we ll discuss handwritten solution in a later version" | A tool that cannot work with the database's version is refused. The substitutes are O395 |
| O391, D922 | "pl/sql yes, cloud ... in a later version. but expect cloud version to be selectable as well." | The PL/pgSQL module from 13 up; Fogbank's managed mode on added versions later, its place kept in the formats |
| O392, D923 | "of course they are allowed." | Upgrade missions between added versions, between two servers and in place |
| O393, D924 | "1.4.1" and the goal above | none needed |
| O386, D925; O394, D926 | "otherwise agreed" | The brick's test at the addition, then the hand-over check; recipes for `postgres`, `postgres-exporter`, `pgwatch` and `prometheus` |
| D928 | "it's possible that some tests/fault could only work from / up to a certain version. Unless specify we will expect those to work for all, but add appropriate field in the scheme to handle that." | [ranges.md](ranges.md) |
| The architect's ten, D930 | "otherwise i agree with your propositions." | [design.md](design.md), "Agreed" |
| The master spec, D933, D934, D935 | "agreed with your recomendations. i approve the specs (but i expect that when we add mysql or other tools, they'll be added to the engine add acceptable list)" | Approved, 19 pinned; a new brick for an outside tool comes with its recipe |
| The build plan, D937; O398, D938 | "approved. we don't quite write code here, it's mostly documents" | Approved with D936's six precisions; no written coding rules |

## What waits for the owner

**O402**, before wave 4's gate: the gate's play (G5) is asked to be
fake-aged and under thirty minutes, and v1.4's two fake-aged setups alone
took thirty and a half. Recommended: play it without fake aging.

Wave 1 of the [build plan](build-plan.md#waves) is merged and wave 2 has
started, its capture recorded (D957–D960); it ends on G4, the owner's
stop. The [wave log](wave-log.md) says where it stands.

O395 and O396 are deferred to later versions.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | What the version does, and when it is done |
| [access-model.md](access-model.md) | Who may add a version, commit it, send it |
| [build-plan.md](build-plan.md) | The chunks, waves and gates it is built by |
| [interfaces.md](interfaces.md) | The captures: names, keys, texts and outputs the chunks share |
| [wave-log.md](wave-log.md) | The build's execution record, the driver's |
| [ranges.md](ranges.md) | Version ranges: the field, where it goes, which items need one |
| [design.md](design.md) | The architect's structural design |
| [map.md](map.md) | The architect's map of the code it touches |
| [proof.md](proof.md) | What is proven, when; tools on 13; upgrades; security |
| [grounding.md](grounding.md) | What was read, built and run, brick by brick, and what was not |
