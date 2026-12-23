> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); the open-questions register's section on v1.4 with its five entries, all closed (O336, O381 to O384), verbatim. Every question still open stays in the live register. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`.

## v1.4: PL/pgSQL (approved)

- **O336** (closed by D886–D888 and D756–D758; raised by D734) — v1.4's scope and
  shape: PL-Q4 to PL-Q9 (the players' tools, where the code lives, the
  dependency on v1.2, the managed database's settings, monitoring, the
  opt-in's form), each accepted as recommended on 2026-12-02; PL-Q1 to
  PL-Q3 closed by D737–D739. Kept here as a closed entry until v1.4's
  archive. Refs: [versions/v1.4/](versions/v1.4/README.md).
- **O381** (closed by D901, 2026-12-09; raised 2026-12-09
  at `dev`'s merge) — The module faults' precondition: the existing
  `requires_option: plpgsql` (recommended, no new field) or D758's
  `option_present`, which duplicates it. Refs:
  [v1.4 master spec](versions/v1.4/master-spec.md) 5.2, 18.
- **O382** (closed by D902, 2026-12-09; raised 2026-12-09
  at `dev`'s merge) — The legacy engine 13 (v1.2): plpgsql_check and
  the `plpgsql` option on engine 19 only, the loader refusing the
  option elsewhere (recommended), or plpgsql_check for 13 too. Refs:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 18.
- **O383** (closed by D914, 2026-12-21, (a); raised 2026-12-21 by
  capture W1, D906) —
  The function panel in a game without the module: the `grafana`
  companion's `postgresql.json` carries it, but the exporter's
  `FUNCTION_STATS` is on only in a game with the module (master spec
  10), so a later scenario without the module that seeds this companion
  shows a panel that stays empty even after the players turn function
  statistics on. (a) the setup skill turns the key on wherever the
  companion's panel is seeded (recommended: the panel never lies);
  (b) the GM drops panels 6 and 7 from the copy in a game without the
  module; (c) leave it. Refs:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.5.
- **O384** (closed by D910, 2026-12-21, (a); raised 2026-12-21 by
  capture W2, D907) — The customers' audit trigger (master spec 6.3). An audit row
  naming a customer is `customer-linked` by the shop's classification.
  Its table either sits outside `classification.yaml` and the register
  fragment, which a player auditing the register rightly flags as a
  gap the answer key does not hold, or inside them, which lists a table
  that games without the module lack. (a) The audit triggers on orders
  only in v1.4: the status history of §2.1. The customers' trigger
  comes with the first scenario that needs it, through the domain
  procedure with its register entries (recommended: no false finding,
  no format change). (b) A module-only classification and register
  fragment (a format addition). (c) The customers' trigger with a table
  left unclassified, accepting the false finding. Refs:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.1.
