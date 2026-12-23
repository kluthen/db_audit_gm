# v1.4.1 — Version ranges

Status: companion of the [master spec](master-spec.md), section 8. The
rule is the owner's (D928); its forms are the architect's design, agreed
(D930).

## The rule

> "it's possible that some tests/fault could only work from / up to a
> certain version. Unless specify we will expect those to work for all,
> but add appropriate field in the scheme to handle that."

One optional field, **`engines:`**, in the form v1.2 gave faults and
domains (its master spec 5.4): comparisons joined by commas (`">=16"`,
`"<15"`, `">=13,<17"`), or a list. A lower bound, an upper bound or both.
**Absent means every version.** The loader already has the one function
that reads it, and everything below uses it.

Two outcomes outside a range, by what the thing does:

- **What is put into a game is refused**, with its range and the node's
  version: a fault, a domain, an option (later a purpose or a module
  file).
- **What only observes is reported "not applicable"**, with its range and
  the version it met: a test, a change check. It is counted apart from
  passes and failures, never dropped from the output, and never makes a
  run green by itself.

A range is for what is truly bound to a version. A test that names a
version by habit is fixed instead.

## Where the field goes

| Item | Declared | Today | Outside the range |
|---|---|---|---|
| Fault | `fault.yaml`, `applies_to.bricks[].engines` | exists | refused |
| Fault on a change's source that also depends on the target | same entry, new `to: {id: postgres, engines: ">=16"}` | prose in `preconditions` | refused, when the target of any change from that node is outside, or there is none |
| Domain | `domain.yaml`, `engines` | exists | refused |
| Purpose, **at its first use** | `purpose.yaml`, by part: `{target: {postgresql: ">=15"}}` | none | refused for the node holding that part |
| Module material, **at its first use** | `{file, engines}` when narrower than the option | none | refused on a node choosing the option |
| Option | `brick.yaml`, `engines` on the option, and `pairs: false` where an upgrade image lacks it | a table in the loader | refused |
| Change check | answer key, `changes[].end_state[].engines` | none | not applicable |
| A brick's own test, part by part | in the test script, `applies "<range>" "<check>"` before the part | hand-written comparisons | not applicable |
| Tool reading a database | `reads: {postgresql: ">=13"}` in the version's file | none | refused ([proof.md](proof.md#tools-against-databases-d921)) |

- **A sealed check has no range of its own.** It judges one fault, so a
  version its check cannot read is one the fault cannot be judged on:
  the fault's range is narrowed.
- **A fault's or a domain's range is judged on the version handed over**,
  on an upgrade node too: a legacy fault may sit on one. After an in-place
  upgrade a fault's check still runs, on the new major. The GM weighs
  that reading against the live system.
- **A change check** is judged on the version its node is due to run:
  `to.engine` on the target, `from.engine` on the source, and both for an
  in-place upgrade, where the same check runs before and after. The
  loader refuses a change with no applicable check left: it could not be
  judged.
- **A test with two forms** (one reading from 16, another below) has no
  range. It branches, and something is checked on every version.
- **A part tied to what the image contains** (pgCluu, the managed mode)
  follows the engine's entry, as today, not a version.

## In the output

A brick's test ends with three counts, and names each part left out:

```
N/A   the image refuses the managed mode (engines <17; this is 17)
stack test: 383 passed, 0 failed, 1 not applicable
```

`gmctl engine add` accepts that result, keeps the list in the version's
file and
repeats it in its report. `gmctl check` prints a change check's line the
same way, and leaves it out of the comparison with `at_handover`.

The catalogue's fault runner takes a group whose faults have different
ranges: it runs those in range and reports the others. Today it fails
such a group and asks for a split.

## With the fault states

[proof.md](proof.md#fault-states-on-an-added-engine) sorts the faults on
an added version. The owner's rule settles its middle state: no range is
a claim to work everywhere, so an untried fault is **expected** to work
and may be picked without asking. The hand-over check then confirms it or
not. A fault that fails there for the version's sake shows that a range
is missing: an issue; adding the range, or making the fault general, is
development. Nothing about it is written into the version's file.

## What needs a range now

**Keep the one they have**

| Item | Range | Why |
|---|---|---|
| `pg-password-md5` | `<14` | scram is the default from 14 |
| `pg-public-schema-create` | `<15` | 15 closed `public` |
| `managed-pending-reboot` | `>=17` | the managed mode |
| `capacity-undersized-server`, `cost-idle-server`, `cost-oversized-server`, `cost-storage-over-allocated` | `>=17` | only because Fogbank's servers run the current version; to re-read with the cloud on added versions |
| `upgrade-removed-settings` (Brackwater's own) | `<15` | the setting is gone from 15 |

**Change**

| Item | From | To |
|---|---|---|
| Option `plpgsql` | 19 alone, in the loader | `>=13`, in `brick.yaml` |
| `pg-definer-path-unpinned`, `pg-etl-swallowed-exceptions` | `>=19` | `>=13`, once seen planted and fixed on 13 and 17; the first needs its own form of planting and check below 16 |
| `upgrade-removed-settings` | target "of 16 or later", in prose | `to: {id: postgres, engines: ">=16"}` |

**No range needed.** The other 21 faults on `postgres`: 18 have read planted on
13 and 19. The three about moves (`pg-logical-slot-retained`,
`move-role-superuser-attribute`, `move-objects-owned-by-postgres`) have
run on 19 alone, and are due on 13. The module's material: the shop's and
the sales reporting's files both load on 13 and 19 without error. The
shop's schema already adapts itself to the version. Brackwater's change
checks name no version.

**Tests: truly bound, a range**

| Part of the `postgres` stack test | Range |
|---|---|
| the upgrade check blocked by the new cluster's checksums | source `<18`, target `>=18` |
| the image refuses the managed mode | `<17` |

The test's other branches (the GM's reserve below 16, its read rights
below 14) check something in both forms, so they need no range.

**Tests: made general, no range**

- `postgres`: the two reserve checks that match `13:` take the form
  "below 16"; the upgrade passes `--no-data-checksums` only to a target
  that knows it (from 18); the "major this node lacks" is computed, not
  15; pgCluu's messages name the engine, not 19.
- `postgres`: "plpgsql_check absent" and "pgCluu absent" follow the
  entry, so 13 gaining both needs no edit.
- `pgwatch`, `postgres-exporter`, `health-check`, `pgbouncer` and
  `bastion` run against the current PostgreSQL only: `pgwatch` and
  `bastion` match 19 literally, and the image is typed in all five. They
  take the database's version as a parameter. An added tool version is
  tested on the current one if it reads it, else on the newest it reads.
  One a release ships is tested in development on every shipped version it
  reads. This is how pgwatch 4.2 gets its run on 13.
- `tools/tests/test_module_faults.py` expects the module faults refused on
  13; it changes with their range.
