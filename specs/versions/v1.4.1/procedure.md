# v1.4.1 — The procedure

Status: draft v3. Everything is `(proposed)` unless cited to a decision.

## Words

- **Engine**: a version line of a brick's tool, as in v1.2 (PostgreSQL
  `15`, postgres_exporter `0.20`). The exact release is its `minor`.
- **Official engine**: listed in the tracked `brick.yaml`, tested by the
  releases.
- **Added engine**: a record made in this clone by the command.

The players see neither word: a version is what the customer runs.

## Commands

| Command | What it does |
|---|---|
| `gmctl engine list [<brick>]` | official and added engines, and what may be added |
| `gmctl engine add <brick> <engine> [--endpoint]` | the stages below |
| `gmctl engine add postgres <engine> --upgrade-to <engine>` | the in-place upgrade image for two engines already official or added: the same stages, on the pair |
| `gmctl engine check` | after an update of the clone: which records still hold, and the command that renews each |
| `gmctl engine remove <brick> <engine>` | drops the record and its image; refused while a scenario or a game in this clone pins it |

`gmctl` already says "engine" for the Docker Engine too. The help texts
and messages say "Docker engine" for that one.

## Stages of `add`

1. **Refuse early.** The brick takes no added version (its reason is
   printed); the engine is outside the brick's range; it is already
   official or already added and valid; a game is deployed on the
   target Docker engine (the test would compete with it).
2. **Resolve.** Read the publisher's index and pick the newest release
   of the line, with each extra package's version or the download's
   SHA-256. Print them. Nothing is written.
3. **Build.** The brick's own Dockerfile with those pins as build
   arguments, tagged with the added engine's suffix. The Dockerfile's
   own assertions (the base libraries' floors, no second major) apply;
   none sets a floor on the tool's own version.
4. **Read the image.** What differs from the brick's current engine is
   read from the image, not typed: settings this engine lacks, settings
   a newer one dropped, defaults that differ on the brick's knobs. For
   13 this was done by hand, from `postgres --describe-config` on both
   images.
5. **Test.** The brick's stack test, on that engine. Parts outside their
   range are reported as not applicable, and do not fail it
   ([ranges.md](ranges.md)).
6. **Record.** Written only when the test passed.
7. **Report** to the GM: the exact release, its end of life, what this
   engine lacks, the faults by state ([proof.md](proof.md)), and for
   each tool the version that reads this engine, or that none does.

A failure at any stage writes no record, removes the image it built,
keeps the log and names the stage. The GM does not repair a recipe: it
offers an official version instead, and the failure is a development
issue.

**Time.** The `postgres` stack test took 457 to 520 s on engines 13 and
19 (v1.2's wave log), 699 s on 15 and 596 s on 17; the build under 30 s
once the base layers are there, longer on a first build. The GM tells the
initiator before starting.

**Rebuild.** An image missing later, or on another host, is built from
the record's pins with the command `fit` already prints. When a pin has
left the publisher's index, it is taken from the publisher's archive
([grounding.md](grounding.md), "Packages").

## The GM's workflow

A step of the setup skill, between the choice of topology and the
writing of the scenario:

1. The initiator asks for a version, or the GM's design needs one. Read
   `gmctl engine list`.
2. Official: pin it, as today.
3. Can be added: say what it takes (time, download, disk) and what is
   less certain than on an official version. Go on only with the
   initiator's agreement.
4. Cannot be added: say so, and offer the nearest version available.
5. Add, then design: the faults from the report's list, the tools from
   those that declare the engine.
6. An initiator who may play is told the version, never the faults'
   states: a list of what works on 15 hints at the catalogue.

An addition never happens after the hand-over: a version is part of
design.

## The GM's permission

Smaller than expected: the GM's definition already sends every platform
operation through `gmctl`, and its setup skill already has it run the
image builds `fit` prints. What changes, in `.claude/agents/` and
`.opencode/agents/` in the same commit:

- `gmctl engine` enters the command reference;
- "Infrastructure" gains one sentence: the GM may add a version through
  that command, which writes the clone's records; it still never edits
  `bricks/`, a record, a Dockerfile or a test.

The command reaches the publishers' sites from the host. Today's builds
already do.

## Making a version official

In development only. `gmctl engine add --official` runs the same stages
and prints the `brick.yaml` entry in place of writing a record. The rest
is a normal brick change: the brick's version, its documentation, the
fault runs on that engine, the security-advisor's check, `.tech`, the
release. This version uses it once, for pgwatch 4.2.
