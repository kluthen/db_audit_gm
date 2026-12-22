# db_audit_gm v1.4.1 — Access model: adding a version of a tool

Status: companion of the [master spec](master-spec.md), approved with it
on 2026-12-22.

It revises [v1.4's access model](../v1.4/access-model.md), which stays in
force in everything this document does not change. It states only who may
add a version to a brick, and who may send it.

## 1. Actors

The earlier actors stand. Two act on the repository rather than in a
game:

- **`developer`**: works on `dev`, and publishes `main` on the owner's
  word.
- **`contributor`**: whoever proposes a version from their own copy of
  the game. Not a member of the project; often the `initiator` of a game.

The `gm` is an agent acting for the `initiator`.

## 2. Resources

| Resource | Operations |
|---|---|
| A version's file, `bricks/<brick>/engines/` | read, add, replace, edit by hand |
| The local branch `engines` | commit, update |
| A request into `dev` | push, open, complete, merge |
| The rest of `bricks/` | edit |
| "Proven by release" | set |

## 3. Who may do what

| Operation | `gm` | `initiator` or `contributor` | `player`, `assistant` | `developer` |
|---|---|---|---|---|
| List versions | yes | yes | no | yes |
| Add or test a version with the command, which commits one file | yes, before the hand-over, with the initiator's agreement | yes | **no** | yes |
| Edit a version's file, a Dockerfile, a recipe or a test by hand | **no** | in their copy, but it is not proposed as an added version | no | yes |
| Commit by other means | **no** | yes, in their copy | no | yes |
| Update the local branch from `main` | on the initiator's word | yes | no | — |
| Push, or open a request | **no**, unless the initiator gives their word for it | yes, from their fork | no | on the owner's word |
| Complete a request; set "proven by release" | no | no | no | yes |
| Replace the pins of a version a release has proven | **no** | no | no | yes, once the brick's version is raised |
| Let a brick go without a recipe | no | no | no | on the owner's decision, recorded |
| Merge into `dev`; publish `main` | no | no | no | on the owner's word |

## 4. When it is refused

| Attempt | What happens |
|---|---|
| Adding while a game runs on this Docker engine | refused: the game is named |
| Adding with other changes in the brick's folder, or a branch behind `main` | refused, with the commands to run |
| A failed test | no file, no commit; the step and its log are named |
| The `gm` asked to repair a recipe or a Dockerfile | it declines and offers another version |
| The `gm` asked to push without the initiator's word | it asks first |
| A request into `main` | not merged: asked again into `dev` |

## 5. Known gaps

- **The `gm`'s limits are its instructions.** No setting of either tool
  blocks an edit under `bricks/` or a commit today, and this version adds
  none.
- **A version nobody reviewed runs in its adder's games.** Its download
  is checked for integrity only. Review comes with the request.
- The version's file says nothing of faults, so a player reading the
  repository learns only which versions exist.

## 6. Changes from the earlier model

The `gm` gains one command that writes a tracked file and commits it. No
right inside a game changes.
