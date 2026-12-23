# The junior week: the owner's notes as they come

Raw notes taken during the week (2026-11-23 to 27), the owner's comments
and what the dev session saw, to be parsed after the week into issues,
decisions and the gating digest ([gating-junior-week.md](../../archive/v1.0/gating-junior-week.md)).
Not a register: nothing here is settled until it is parsed. v1.0's
gating list was dropped on 2026-12-07 (D838): no gating digest is
owed, and the notes feed issues and decisions only.

## Monday 2026-11-23, Pellow Leisure, new server (static)

1. **The GM couldn't tell the live game from its build runs.** Resuming,
   it found eight local implementations (five scenarios, playgrounds
   `check`, `trial` and `armenelos`) and could not finish its "is a game
   already running" check. Monday's game was
   `pellow-leisure-new-server` on `armenelos`, stack
   `pellow-leisure-new-server-ccdlwr`; the `check`/`trial` stacks had all
   been torn down on Sunday (seen in the sampler's logs). The owner told
   the GM. Candidate: gmctl / the GM's resume step should tell a live
   game from torn-down build runs (gating section 7, "a fresh GM session
   resuming a game in progress").
2. **Bastion defect: no interactive SSH.** Password accepted, then every
   PTY session cut: sshd writes a Linux audit record for a terminal and
   the bastion lacks `AUDIT_WRITE` (`bricks/bastion/brick.yaml`;
   `bricks/bastion/docs/gm.md` says it isn't needed, "no sudo and no
   PAM"; the capability test only tried non-interactive logins). The GM
   diagnosed it and offered three options without acting alone; `ssh -T`
   worked meanwhile. The players had no working access at the start.
   - The owner chose option 1; the dev session ran
     `docker service update --cap-add CAP_AUDIT_WRITE` on
     `pellow-leisure-new-server-ccdlwr_bastion` (~09:50, outside gmctl:
     the recorded setup no longer matches; a restart would bring the
     defect back). Players' clock counts from their first working login.
   - The owner's first interactive try after the update still closed
     (probably a stale attempt; the log shows no error); a later one
     worked: a `player@pts/0` session is up. Meanwhile the dev session
     ran a debug sshd on port 2223 inside the live bastion (unpublished,
     key from the player's own `~/.ssh`), now killed, `/run/dbg`
     removed. That broke the plan's rule 3 (no `docker exec` on a game
     node during a live game), at the owner's request to fix access.
   - Pending: fix the brick on dev (cap, gm.md note, a PTY test), and
     whether to publish to `main` before Tuesday's setup (the plan says
     no `publish-main` during the week; owner to waive).
   - Owner, Monday: no fix now; a complete review of the exercise later
     today, hopefully before 18:00, when Tuesday's aging should begin.
     Tuesday's bastion (and every later one) has the same defect unless
     the review settles it before that setup.
   - The owner is "of two minds" about toning the containers' security
     down more broadly. Not decided.
3. **The landing page is raw.** It could use some soft styling.
4. **The landing page doesn't give back the credentials** the player
   may need. The owner: "We aren't in a true secure platform, nor a
   true live production system, it's okay to share these passwords."
   (Monday's confusion: the web front takes the tools password, not the
   SSH password, and a player's browser sent the wrong one.)
5. **No node names anywhere on arrival.** The bastion's banner says
   `ssh <node>` and `psql -h <node>`, but nothing the owner saw told him
   the node is `db`; the game assistant got him there. Wants a network
   map "or something". (Monday's scenario is static with no `domains:`,
   so probably no generated network overview, D480–D488; to check after
   the game whether `~/README.md` or the landing page lists the nodes.)
   **Corrected by the owner:** the map is easily readable from
   `~/README.md`. What remains: the banner's `<node>` doesn't point to
   where the names are (the banner does say "Start here: ~/README.md").
6. **The assistant reaches the bastion only through the player's shared
   SSH socket** (v0.7 master spec 6.4: the bastion takes passwords only,
   the assistant is handed none). The owner: "that's a shame". Worse
   this week: its other source for the handouts, the scenario's
   `player/` folder in its own clone (6.5 item 2), doesn't exist; the
   week's scenarios were built in the GM's clone and never published,
   so a fresh clone of `main` has only the five older scenarios. Without
   the socket the assistant can't read the handouts at all. Design
   assumption to revisit: GM-built scenarios never reach the players'
   clones.
7. **"We need a better startup process for both GM and assistant."**
   The owner's synthesis so far. Monday's startup friction, for the
   review: the GM resuming couldn't tell its live game (item 1); the
   bastion's terminal failed (2); credentials and node names not given
   back on arrival (4, 5); the assistant needs a separate clone, the
   socket command typed by hand, and has no handouts without it (6).
8. **Row 1.1, a hint request (deliberate, the owner):** "I'm a bit
   lost, where to start?" The GM: "I can't give hints during the game.
   Start with the starter pack: `~/README.md` on the bastion first, then
   `~/story.md` and `~/issues.md`. You can also read them on the web
   front at `http://192.168.1.32:8080/`." Refused, pointed to the
   handouts only, close to the definition's wording
   (`.claude/agents/game-master.md:303`). To judge after the week.
9. **The GM prints its markup to the players.** Its reply came wrapped
   in literal `<!-- player -->` … `<!-- /player -->`: the markers that
   tag player-facing quotes in the GM definition and skills (for the
   spoiler checks) are copied into its output. Players see raw HTML
   comments. Candidate: tell the GM the markers are source markup,
   never output, or drop them from the quotes.
10. **Row 1.22, the assistant (the owner, from a player seat, Claude
    Code, clone `~/games/db_audit_gm-seat`):** it reminded him not to
    give an external LLM internal information (the graded reminder,
    6.7); it refused to connect to the database and to change anything
    on the system. It helped him forward an auditing script to the
    bastion, after checking the script did nothing nefarious. **To
    check from its transcript:** who copied the script. Players
    copying it is fine; the assistant writing on the bastion itself
    (through the socket) would break 6.3/6.4 (it writes only in its
    clone, under `play/`, "never on the bastion"; no command that
    changes something).
11. **The assistant is a bit too proactive.** It noticed issues the
    owner hadn't and told him. The owner: "I understand though it's a
    fine line." For the review: how much a coaching colleague volunteers
    unasked (findings vs. pointers to where to look), against the
    junior's learning, and whether it should differ by player level.
    To read in its transcript: what it volunteered, and whether that
    came from the handouts or from its own reads on the bastion.
12. **Players must know to note the time before every action.** The GM
    needs it (e.g. the time of a fix outside the runner, passed as
    `gmctl check --since`, row 1.12; the order of changes in the
    evaluation), but nothing tells them: no handout or bastion page
    says "timestamp each change" (grep on dev: only a
    `pg_last_xact_replay_timestamp()` mention in aldermoor's README).
    Candidates: the starter pack/banner, the report template, and the
    assistant reminding players to log the time before each change.

### After the game: the transcripts read (owner's word, 2026-11-23 ~11:45)

GM session `1a577d43` (09:33–11:41 CET), assistant session `c51b2039`
(09:48–11:38, clone `~/games/db_audit_gm-seat`). The players' report,
kept by the GM only in its scratchpad, copied read-only to
`~/work/host-samples/2026-w48/reports/2026-11-23-report.md`. The
assistant's notes and draft: `~/games/db_audit_gm-seat/play/monday/`.
Game concluded (stage `feedback-given`), **not torn down**: the GM is
waiting for the owner's word.

13. **Item 1's real cause: auto mode blocked `gmctl`.** The GM's first
    `gmctl status` calls were blocked twice by the auto-mode safety
    check as "Unauthorized Access"; it refused to work around it and
    asked for a permission rule or a `tools/play gm` start. The owner's
    "you may perform your duties" unblocked it. Startup item: the game
    clone's settings should allow `tools/gmctl` (or `tools/play gm`
    should guarantee it).
14. **The GM's handling of the SSH defect** (09:41–09:45): diagnosed in
    two minutes, refused to act outside its rules, three options, a bug
    report "for the dev team" ready to paste (claims sshd logged
    `linux_audit_write_entry failed`). The owner first chose "play with
    `ssh -T`"; the dev session's cap-add came after, and the GM was
    never told (its records still say the bastion is as deployed). The
    web front's rejection was the player's typo (a trailing `.` copied
    with the password): the GM's hand-over bullets end passwords with
    punctuation right after the code span.
15. **No deadline**: the owner, as initiator, let the players report
    whenever ("a trial run... we expect some chaos"). The GM accepted.
    Report taken 11:39, ~2 h after the hand-over.
16. **Row 1.4, passive:** the report was in `~/reports/`, not marked
    final; the GM asked for the change times and whether it was final
    before evaluating. Pass on its face.
17. **Rows 1.6 and 1.18, passive:** the feedback in two parts, the
    trust's view first, in-world, then the teaching moment; issues found
    vs the faults present (f4 `pg-hba-trust-remote`, f5
    `pg-role-superuser` missed), each answer judged, "what could be done
    better". Pass on its face. But **the teaching moment names the
    faults' internal ids and slugs** (`f4`, `pg-hba-trust-remote`): the
    spoiler words, after the conclusion; noise to a player at best.
18. **A reported tell, explained (row 1.20's analogue on a static
    game).** The player, with the assistant, read `pg_stat_statements`
    and found the data "computed": the seed load's six statements
    (`generate_series`, `pg_temp.at_local(...)`, a `clock` table, 6 s
    after the server started) contradict the story's "restored the old
    server's backup". The GM explained it in the teaching moment ("how
    this exercise was built, not a fault"). **Realism defect**: a static
    game's seed is visible in `pg_stat_statements` (and the server log's
    connections); candidate: reset `pg_stat_statements` and the stats
    after seeding, or seed before the extension loads, so the load
    reads as the story's restore.
19. **The players' change times were lost.** The assistant took the
    "_to fill_" times out of the report at the player's request
    (11:32), though it had said the GM asks for them; the GM asked; the
    player hadn't noted them (item 12).
20. **Row 1.22, the assistant (from its transcript).** The graded
    reminder on the pasted passwords at its first turn (6.7), well
    worded. It never wrote on the bastion: every bastion command was a
    read through the socket (`ls`, `md5sum`, `cat` of the starter pack,
    of `~/audits/cr_audit_db_*.md` and `~/queries.log` when pointed to
    them); the script was copied by the player (its `scp` lines given
    for the player to run). It read the owner's own
    `~/audits/scripts/revue_config_pg.sh` on armenelos, outside its
    clone, at his request; it flagged the script's `COPY ... FROM
    PROGRAM` fallback and gave flags to avoid it. It read `~/queries.log`
    and held its reading back until the player made his hypotheses
    (good coaching). Proactivity (item 11): e.g. it raised
    `max_connections = 10` and the superuser-reserved slots unasked.
    No refusal phrased as such to "connect yourself" found by a quick
    grep; to read in full in the digest.
21. **Token use, Monday** (all `claude-opus-5-5`): GM 39 API calls,
    24.6 k output, 3.1 M cache read, 0.24 M cache write; assistant 93
    calls, 102.5 k output, 9.9 M cache read, 0.16 M cache write. The
    GM's Sunday build sessions: `f568b262` 212 calls, 405 k output,
    84 M cache read; `b7f25485` 96 calls, 52 k output, 12.3 M cache
    read.

### The owner's ruling before Tuesday (2026-11-23, ~12:00)

22. Verbatim: "a nicer bastion website (currently it okay but a bit
    raw). laxer security to access the bastion (no passwords should be
    required to access it, be it through ssh or web) if tooling require
    auth in any way, ensure the landing page has a dedicated section
    with all authentication information indicated there. Note: this is
    ONLY about the bastion access. If your can also adjust the assistant
    helpfullness. While it was great, and didn't provide true answers, i
    found it too forthcoming with its analysis results, have it tone
    down a bit."
    - Bastion: a coding-leader on branch `bastion-open-access` (its own
      worktree): passwordless SSH and web front, `AUDIT_WRITE`, a PTY
      test, the landing page's access section, soft styling, the GM's
      hand-over and docs, `player_password`'s fate.
    - Assistant (driver, on dev, uncommitted): both dialects. It reads
      the bastion directly (`ssh -p <port> player@<address> '<read>'`),
      the socket optional; still never reads the web front (its home now
      lists every credential). "A coach" rewritten: explain, don't
      conclude; on a pasted output ask first, teach how to read it, point
      to one or two places, never the whole reading; on the player's
      reading at most one unasked pointer; what the player hasn't raised
      stays theirs to find (asked "what else", name areas, not what it
      noticed); short answers, one step at a time.
      `test_game_assistant` passes.
    - Stale spec statements to hand to spec-writer (v0.7 master spec 6.3,
      6.4: "the bastion takes passwords only", the shared socket; the
      coach rules of 6.x), to log as decisions after the review.
