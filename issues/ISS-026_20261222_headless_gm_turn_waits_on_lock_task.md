# Issue: a headless GM turn does not exit while its own background task holds the Docker lock

**ID:** `ISS-026_20261222_headless_gm_turn_waits_on_lock_task`
**Ref:** `ISS-026`
**Date:** 2026-12-22
**Severity:** Low
**Status:** Open
**Component:** `.claude/agents/game-master.md`
**Affects:** agent-driven gate plays (`claude -p --agent game-master`, the G5/G4 relays); `.opencode/agents/game-master.md`; `.claude/skills/game-master-setup/`
**Seen on:** v1.4-w3 at 50d71c37; v1.4 G5 relay
**Reported by:** found at v1.4 wave 3's G5 (the relay agent)

---

## Summary

In the G5 relay, the GM's headless setup turn printed its hand-over but
did not exit: a background task it had started to hold
`/tmp/dbagm-docker.lock` for the play kept the session alive. The relay
lost 9 min 23 s and read the hand-over from the session transcript. An
interactive game is unaffected; headless gate plays are slowed and their
play times inflated.

---

## What happens

### Expected

A headless GM turn ends when the GM has handed over; a lock kept for the
play outlives the turn without holding it open (or the relay is told how
to read the hand-over).

### Observed

The turn kept running until the background lock holder was dealt with.

### How to reproduce

1. Run the GM headless (`claude -p --agent game-master ...`) and ask it
   to set up a game holding the Docker lock through the play.
2. Watch the turn after the hand-over text appears.

Step 1's wording is the relay's; guessed in part.

---

## Cause

**Lead**: Claude Code's headless mode waits for the session's background
tasks; the GM held the lock with one (a `flock ... sleep`-style holder,
`hold.sh` in its scratch folder).

---

## Spec and intent

- Specs and decisions: the build plans' Docker lock delta; G5's text
  (the GM agent sets up, the player plays).
- Intent records: none recorded.
- Verdict: **spec gap** in the gate tooling only (how a headless GM holds
  the lock across turns is not written).

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High in headless gate plays |
| Impact | Low: wall-clock time and play time inflated |
| Detectability | High |
| Current mitigation | read the hand-over from the transcript |

---

## Recommended fix

**Short term:** the relay brief asks the GM to hold the lock with a
detached process (`setsid`/`systemd-run --user`) rather than a session
background task, and to release it at teardown.

**Medium term:** a `gmctl` lock verb (hold/release) the GM uses in any
mode.

**Test:** the next gate relay times its setup turn's exit against the
hand-over.

---

## Extra data

G5: hand-over 11:00:36 CET; the relay read it from the transcript 9 min
23 s later.

---

## References

- `.claude/agents/game-master.md`, `.claude/skills/game-master-setup/`
- `specs/versions/v1.4/wave-log.md` (Wave 3, G5 play)

---

## Change log

- **2026-12-22**: filed.
- **2026-12-22**: the owner defers it to the next version (v1.4 wave 3 report).
