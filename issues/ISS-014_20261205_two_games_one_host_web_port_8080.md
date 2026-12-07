# Issue: two games can't run side by side on one host, because both web fronts need port 8080

**ID:** `ISS-014_20261205_two_games_one_host_web_port_8080`
**Ref:** `ISS-014`
**Date:** 2026-12-05
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/model.py`
**Affects:** `tools/gm/fit.py` (fit says yes to two games that can't both deploy), the deploy's published ports, the bastion brick's web front, multi-game hosting (the release test's games A and B)
**Seen on:** armenelos; v1.2-rg a4189449; the v1.1+v1.2 joint release test, step 3
**Reported by:** found by the GM agent while designing the release test's two games

---

## Summary

The loader requires every bastion to publish its web front as
`{port: 8080, default: 8080}`. The deploy publishes it in host mode and
offers no way to pick another host port. So a second game on the same
swarm host can't start its bastion. `gmctl fit` checks one game's
resources at a time and never compares ports across games. It accepted
the two games together, and that yes was wrong. The SSH port can be
moved (game B used 2223); the web front port can't.

---

## What happens

### Expected

The v1.2 plan's release gate, "The host": "both games age side by side
when `fit` accepts them together". `fit` accepting two games should mean
they can both deploy.

### Observed

`fit` accepted `v12test-skerrow-ferries` and `v12test-brackwater-inplace`
on declared shares of armenelos. The GM then found that both bastions
need host port 8080, so the second deploy would fail. The release test
fell back to the plan's other path: game B aged for real, game A
fake-aged afterwards.

### How to reproduce

1. Take two scenarios, each with a bastion node (every scenario has one).
2. `gmctl fit` each on one host with shares that add up within the host.
   Both are accepted.
3. Deploy both. The second bastion's 8080 publish clashes (guessed: the
   deploy wasn't run, the clash was read from the code).

---

## Cause

**Confirmed** for the loader rule; **Lead** for fit's lack of a
cross-game port check (the GM's reading, not traced line by line).

```
tools/gm/model.py:50     WEB_FRONT_PORT = 8080
tools/gm/model.py:2169   if not any(x.get("port") == WEB_FRONT_PORT
                                    and x.get("default") == WEB_FRONT_PORT ...)
                         -> "no {port: 8080, default: 8080}, which the web front needs"
```

### Where this pattern exists today

Any other fixed published port (the SSH front's default is 2222; a
scenario can move it).

---

## Spec and intent

- Specs and decisions: v1.2 build plan, "Release gate" / "The games'
  shapes" ("The host"); the web front design that ties it to port 8080
  (v0.6/v0.7 web-route decisions, D480 onwards).
- Intent records: none recorded.
- Verdict: **spec gap**. Running two games on one host side by side
  was never specified. The spec owner decides whether it's supported (a
  host port chosen at deploy, fit checking ports across live games) or
  ruled out (fit refuses while another game holds 8080).

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Low: one game per host is the norm; it bites only test runs or a GM who hosts two games |
| Impact | Medium: the second deploy fails after fit said yes |
| Detectability | High: the deploy fails on the port |
| Current mitigation | run games one after another |

---

## Recommended fix

**Short term:** `fit` (or `deploy`'s preflight) refuses when another live
game on the engine already publishes 8080, naming that game.

**Medium term:** let deploy pick the web front's host port (a published
port's value distinct from its default), and give the players the URL
with that port.

**Long term:** spec-writer rules on multi-game hosting.

**Test:** a `test_fit` case with a second game's 8080 already published;
a deploy test publishing the web front on 8081.

---

## Extra data

The GM's design report, release test step 3 (session fc17271f, the
driver's scratchpad `rt/game-ab/`).

---

## References

- `tools/gm/model.py:50`, `:2166-2173`
- `tools/gm/fit.py`
- `specs/versions/v1.2/build-plan.md`, "Release gate"

---

## Change log

- **2026-12-05**: filed.
