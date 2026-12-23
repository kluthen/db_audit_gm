> **Archived 2026-12-23.** v1.0 was released on 2026-11-24 (tag `v1.0` on `main` `2a310a4`) and its gating list dropped on 2026-12-07 (D838); entries D674 to D676 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.0/`), still written from `specs/`.

- **D674 (2026-11-24, the owner, "ok we will tag v1.0 and we will
  begin working on v1.1"): v1.0 released on the owner's word,** tag
  `v1.0` on `main` `2a310a4`, published from `dev` `1dae627`: v0.1 to
  v0.7, plus D675 and D676. It had no master spec, build plan or gate of
  its own: its unrun gating checks and the junior week's unjudged rows
  are carried to v1.1's release gate, not waived; the week runs to
  Friday, judged after it against that gate; v1.0's archive follows the
  week. Now in: [v1.0 page](versions/v1.0/README.md#release-notes);
  [roadmap](versions/README.md#v10-gating).
- **D675 (2026-11-23, the owner, after the junior week's first game:
  "no passwords should be required to access it, be it through ssh or
  web", "ONLY about the bastion access"): the bastion's open access,**
  `bastion` 0.8.0 (`d467c23`): SSH by OpenSSH's `none` method (an empty
  password, `PermitEmptyPasswords yes`, `UsePAM no`), the web front with
  no login, `player_password` gone; the home opens on
  `<section id="access">`, every credential the players' tools need;
  `AUDIT_WRITE` for terminal sessions. Now in:
  [planes-and-access.md](planes-and-access.md#credentials-and-the-way-in-d31);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release); O329.
- **D676 (2026-11-23, the owner: the assistant "too forthcoming with
  its analysis results, have it tone down a bit"): the game assistant
  reads the bastion directly and coaches with less of its own
  analysis** (`cfb9a70`, both dialects): one read-only `ssh` command at
  a time as `player`, the shared socket optional, never the web front;
  it asks first, teaches how to read an output, adds at most one
  unasked pointer, and leaves what the player hasn't raised to them.
  Now in: [planes-and-access.md](planes-and-access.md#the-game-assistant-from-v07);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release).
