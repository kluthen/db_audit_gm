> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D625 to D629 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D625 (2026-11-24, the owner, "ok yes we should build this. and
  prepare a simple example scenario"; "this will be bundled into v1.0
  once this week is done"): Fogbank Cloud is built in v1.0, after the
  junior week,** as the research's first cut proposed it: our own
  provider in `gmctl`, no AWS emulator. This overrides D205's "after
  v1.0". The owner first answered "v1.1" and corrected it with the
  sentence quoted. Closes O130; its open parts are O314–O325. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#1-concept-and-objective) 1, 6.1 (the drafts
  moved to `versions/v1.1/`). **Amended by D643**: Fogbank is v1.1, its
  own version, after v1.0.
- **D626 (2026-11-24, the owner): the cut includes the managed
  database,** as research P5 built it: the master user without
  superuser, the parameter set, pending reboot. Chosen over keeping it
  for later. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#7-the-managed-database) 7;
  [v1.1 access model](versions/v1.1/access-model.md).
- **D627 (2026-11-24, the owner, "something funsy but that clearly
  indicates it's a cloud provider, otherwise you're free to choose"):
  the provider is Fogbank Cloud,** spec-writer's pick under that
  leave. The console is the Fogbank console, and the CLI `fogbank`.
  Runners-up Cloud Cuckoo and Soggy Compute; Mizzle and Overcast
  collide with real cloud products. No trademark registry was searched.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#4-glossary-additions) 4.
- **D628 (2026-11-24, the owner): real figures, on AWS's principles,
  not a copy of AWS** ("having true figures might be better than a
  scaled down version. but it should follow the same principles as what
  aws provides"). Families and doubling sizes on CPU and memory, and
  storage separate and billed. v1.0 enforces only what swarm enforces;
  other dimensions enter with the faults that need them. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#63-types) 6.3, 6.4.
- **D629 (2026-11-24, the owner, "yes we do need pricing and a nice
  budget page. Keeping unused, or ill sized nodes is going to be
  detrimental"): pricing, and a budget page in the console.** Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#9-pricing-and-the-budget-page) 9.
