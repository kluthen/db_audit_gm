# v1.4.1 — Formats

Status: draft v3. Everything is `(proposed)` unless cited to a decision. Field names are drafts;
their shape is what matters.

## The brick's declaration

`brick.yaml` gains one required block, in one of two forms:

```yaml
additions:                      # postgres
  engines: ">=13,<19"           # what the recipe is written for
  source:
    kind: apt                   # apt | github-release | ...
    repository: pgdg
    packages:                   # build argument -> package
      PG_PACKAGE: {name: "postgresql-{engine}"}
      PG_CRON_PACKAGE: {name: "postgresql-{engine}-cron"}
      PG_AUDIT_PACKAGE: {name: "postgresql-{engine}-pgaudit"}
      PG_PLPGSQL_CHECK_PACKAGE: {name: "postgresql-{engine}-plpgsql-check"}
      PG_CLUU_PACKAGE:          # by engine: 5.0 collects from 17 only
        - {name: pgcluu, engines: ">=17"}
        - {name: pgcluu, engines: "<17", version: "4.0"}
  suffix: "pg{engine}"
  test: tests/run-stack-test.sh
```

```yaml
additions:                      # scheduler
  none: "The game's own program: its versions are the brick's."
```

- **Data, not a script per brick.** A new brick writes the block; code
  is needed only for a new kind of source. This is the goal (D924) on
  the developer's side. MySQL's repository is an
  `apt` source with another address and key.
- **A development test refuses a brick with neither form**, so a new
  brick cannot forget the question.
- **The test script takes the engine** as `postgres`' does today, and
  reads added engines through the loader.
- **A brick with an `additions:` recipe has an `engines:` list.** Only
  `postgres` has one today; the others name one implicit engine, their
  exact release. Converting one turns `0.21.1` into engine `0.21`, minor
  `0.21.1`: the loader already wants the minor to extend the engine. The
  current engine keeps its bare image tag, so existing scenarios stay
  valid.

## The record

One file per added engine, `local/engines/<brick>-<engine>.yaml`, at the
clone's root. `.gitignore` already ignores every `local/` folder, so an
update never conflicts and nothing is published.

It holds:

- the engine entry, in `brick.yaml`'s own shape, so every reader works
  on it unchanged; `upstream_eol` may be null when the publisher states
  none; `notes` is text, not an anchor in a tracked document;
- the brick's id and version it was tested with;
- the exact pins, checksums included;
- the test's result, date and log, with the parts not applicable and
  their ranges ([ranges.md](ranges.md));
- the vulnerability check: `none`, or its result ([proof.md](proof.md));
- a format number, and nothing about the machine, the game or the
  scenario, so that the file can later be sent upstream as it is (O396).

An in-place pair has its own record, `<brick>-<from>-<to>.yaml`, naming
the two engines, their pins and the pair's own test.

`status` is `supported` before the end of life, `legacy` after. Never
`current`: the brick's default does not change.

**The record travels with the scenario** (D919). A scenario pinning an
added engine gets a copy, `scenarios/<id>/engines/`. Without it the
scenario breaks on another machine, and the game's README tells its
users to start from a fresh clone, which has no record. A copy lets the
new clone rebuild the same release; the clone runs the test once and
writes its own record.

## Identity

- **No brick version bump.** v1.2 says adding an engine is a change that
  bumps the brick. That holds for official engines. An added one
  changes no file of the brick and no existing image: its tag is its
  own, `postgres:<brick version>-pg15`.
- **Faults need no edit.** `applies_to` lists brick versions; an added
  engine keeps the brick's version, so the lists still match. The
  engine range is a separate field.
- **A record is valid for one brick version.** After an update that
  changes the brick, the loader refuses the record and names
  `gmctl engine check`.

## Precedence

1. The tracked `brick.yaml`. When a release makes the engine official,
   the record is ignored and `engine check` says it can go.
2. The clone's record.
3. The scenario's copy, which only feeds `add`: the loader never runs a
   scenario on it alone.

## The catalogue

`bricks/CATALOGUE.md` is tracked and a test fails when it is stale: it
must never list added engines. `gmctl engine list` shows both, and
`gmctl catalogue` ignores records.

## Options limited to some engines

The `plpgsql` option's limit to 19 is a table in `tools/gm/model.py`
(`OPTION_ENGINES`; spec D902, D905), read by an exact list of engines.
v1.5's TimescaleDB option needs one too. An `engines:` range on the
option in `brick.yaml` puts the rule with the brick, and an added engine
in the range has the option without an edit.

For `plpgsql` the range becomes `">=13"` (D922), wider than v1.4's D902,
which kept 13 out because its plpgsql_check is frozen at 2.7.15. The
pair image has no plpgsql_check and keeps refusing the option. The
module's two faults say `">=19"` only because the option did: their range
follows it once each has been run on 13 and 17.

## A managed server on an added version

Not in this version, but nothing here may prevent it (D922). Today's
format already allows it: a managed node pins its engine as any node
does, and the loader refuses the managed mode only where the engine's
entry lacks `managed: true`. An added engine's record says
`managed: false`. Later work is the recipe's own range for the mode (it
needs 17 or newer today), the managed test on that engine, and Fogbank's
lists of settings, which are written for 19. No field changes meaning.
