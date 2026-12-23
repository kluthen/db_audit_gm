> **Archived 2026-12-23.** v1.2 was released on 2026-12-07 with v1.1 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entry D839 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`.

- **D839 (2026-12-07, the owner, accepting the recommendation on O373):
  a change's `constraints.window` counts from the planned hand-over
  fixed at render (`timeline.planned_handover`), else the first
  hand-over;** scheduled handouts and releases stay on the first
  hand-over. Amends D778 for the window only, so a story's clock times
  hold however late the hand-over. Closes O373. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#153-the-downtime-measure) §15.3, §15.4;
  [master spec](versions/v1.2/master-spec.md#74-downtime-the-objective-measured) 7.4.
