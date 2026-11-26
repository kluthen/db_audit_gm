# Issue: the GM's session shows the bundled `design` and `doctor` skills

**ID:** `ISS-012_20261126_gm_session_shows_bundled_design_doctor`
**Ref:** `ISS-012`
**Date:** 2026-11-26
**Severity:** Low
**Status:** Open
**Component:** `tools/play`
**Affects:** `.claude/game-master.settings.json` (generated), the GM's Claude Code session, v0.7 access model 9 (known gaps)
**Seen on:** armenelos; Claude Code 2.1.332; dev during v1.1 wave 2's gate (v1.1-w2 at 3c31e08, now dev 834c2c4); GM regression smoke on `bookshop-new-server` through `tools/play gm --dev`
**Reported by:** found at v1.1 wave 2's gate (the gate's coding-executor read the GM's start-up skill list)

---

## Summary

A GM session started by `tools/play gm` lists two skills besides its own
eight: `design` and `doctor`. v0.7 recorded one such leftover, the bundled
`plugin-authoring` (a known gap, D609), and the session still shows it.
`design` and `doctor` are new: the generated settings turn bundled skills
and every user and clone skill off, and these two pass through. The GM's
definition says it uses no skill but its own, so this is a stance risk, not
a leak of the answers.

---

## What happens

### Expected

The GM's session sees only its own eight skills (v0.7 capture W2 item 3,
master spec 7.6), with `plugin-authoring` as the one recorded exception.

### Observed

At start-up the session lists `design`, `doctor` and `plugin-authoring`
beside the eight. `skillOverrides` turns 45 skills off; `disableBundledSkills`
is on; automatic memory is off. Neither name sits in the user's skills
directory or the clone's, and no plugin is enabled (`enabledPlugins` is
null).

### How to reproduce

1. On dev, run the GM through `tools/play gm --dev` (the wave gate's shim
   method: `-p --max-turns 20 --output-format stream-json`), on any
   scenario.
2. Read the session's init event: its skill list.
3. Look for `design` and `doctor` among the skills.

---

## Cause

**Lead**: like `plugin-authoring`, they look bundled with this Claude Code
version (2.1.332) in a way `disableBundledSkills` doesn't reach, and since
`tools/play` builds its `skillOverrides` list from the user's and the
clone's skill directories only, nothing names them.

```
tools/play:94-102  names = names_in(<config>/skills) | names_in(<clone>/.claude/skills ...)
                   "skillOverrides": {name: "off" for name in sorted(names - own)},
                   "disableBundledSkills": True,
```

### Where this pattern exists today

The game assistant's settings (`.claude/game-assistant.settings.json`) are
built differently; whether its session shows the same skills is unchecked.

---

## Spec and intent

- Specs and decisions: v0.7 master spec 7.6 (the GM's skills), capture W2
  item 3, D609 (the known gap, `plugin-authoring`); v0.7 access model 9.
- Intent records: none (no intent record in this repository).
- Verdict: **code bug** if `skillOverrides` can name bundled skills (then
  the launcher should list them too); otherwise a **spec gap**: access
  model 9's known gap to widen to every bundled skill the tool keeps
  showing.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Medium: every GM session shows them |
| Impact | Low: the GM's definition forbids skills not its own; neither skill reads the answer key |
| Detectability | Low: only in the session's init skill list |
| Current mitigation | the GM's stance; the launcher's plugin warning (names plugins only) |

---

## Recommended fix

**Short term:** check whether `skillOverrides: {"design": "off", "doctor":
"off", "plugin-authoring": "off"}` hides them; if so, add the bundled names
to `tools/play`'s list.

**Medium term:** have the launcher read the session's actual skill list (a
dry start) and turn off every name not the GM's own, or warn on it.

**Long term:** a tool-side way to start a session with an explicit skill
allowlist.

**Test:** the GM regression smoke checks the init event's skill list
against the eight plus the documented exceptions.

---

## Extra data

The wave 2 gate's GM transcript was kept in the driver's session
scratchpad (`gm-smoke.jsonl`), not in the repository.

---

## References

- `tools/play` lines 50-131 (the GM settings generator)
- `tools/tests/smoke-scenario.sh`
- specs/versions/v0.7/README.md "Known limits"; specs/versions/v0.7/access-model.md 9
- specs/versions/v1.1/wave-log.md, wave 2's gate entry

---

## Change log

- **2026-11-26**: filed.
