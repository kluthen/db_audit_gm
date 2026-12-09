# Issue: a resize or reboot cut by a Docker error leaves the server in flight

**ID:** `ISS-021_20261209_provider_change_stuck_in_flight_on_docker_error`
**Ref:** `ISS-021`
**Date:** 2026-12-09
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/provider.py`
**Affects:** `resize` and `reboot` handlers, `wait_new_healthy`, the state file `/run/fogbank/state.json`, `gmctl provider status`, drift checks and sampling (both skip a server in flight), `tools/tests/provider-stack-test.sh`
**Seen on:** armenelos, local swarm engine; v1.3-w3 at d2409631; `provider-stack-test` in the v1.3 wave 3 gate, game `v11test-provider-xghqjv`, 2026-12-09 06:16 UTC
**Reported by:** found while tracing the wave 3 gate's provider failure

---

## Summary

When a Docker command fails while the provider is in a resize's or a
reboot's health wait (the daemon restarted, unreachable, or the socket
refused), the handler's exception escapes past every status update: the
request ends `failed: internal error`, no rollback is tried, and the
server's status stays `modifying` (or `rebooting`) for the rest of the
provider's life. Drift checks and sampling skip a server in flight, so the
server falls out of both, and the players' state file shows a change that
never ends, while the service's type label is already the new type.

---

## What happens

### Expected

A change that cannot finish ends in a settled status: `available` when the
server is healthy, `failed` otherwise (as `recover_statuses` does for a
provider restarted mid-change), and a resize that does not turn healthy is
rolled back (`failed: rolled back`, v1.1 master spec, Fogbank resize).

### Observed

Gate run, step "rollback: wal_buffers 1500MB, then archive mem.l -> std.m":
the request ended `failed: internal error` after about a minute instead of
`failed: rolled back` after the health timeout; the label stayed `std.m`,
the service's memory 512 MiB; the state file still read archive `mem.l`,
`modifying` 50 s later; `gmctl provider status` likewise.

### How to reproduce

1. `sh tools/tests/provider-stack-test.sh` (under the docker lock).
2. While the "rollback" step waits for the health timeout, restart the
   Docker daemon (`sudo systemctl restart docker`). (Guessed as a
   deliberate trigger; the gate met it by an unrelated `apt install
   docker-ce` upgrade at 07:15:47 CET, the daemon back at 07:16:12.)
3. Look at the request's outcome, the provider's journal
   (`journalctl --user -u dbagm-<game>_provider.service`) and the state
   file's server status.

---

## Cause

**Confirmed** (provider journal of the gate run, and the code).

```
07:16:05 fogbank: node bastion: docker ps -q --no-trunc: Cannot connect to the Docker daemon ...
Traceback ... provider.py line 412, in resize
    if wait_new_healthy(ctx.docker, service, old_containers, HEALTH_TIMEOUT):
  provider.py line 322, in wait_new_healthy
    for container in running_containers(docker, service):
  docker.py line 136, in run
tools.gm.docker.DockerError: docker ps -q --no-trunc: permission denied while trying to connect to the docker API
```

`resize` (`tools/gm/provider.py` 380-421) guards only the steps up to
`docker service update` with `try/except`, which sets `available` or
`failed` before re-raising. The health wait (`wait_new_healthy`, 316-327,
which calls `running_containers` and lets a `DockerError` through) and the
rollback after it are outside that guard. `requests.Spool.run`
(`tools/gm/requests.py` 469-481) turns the exception into `failed:
internal error`; nothing resets the status, and `recover_statuses` (795-807)
only runs when the provider starts.

### Where this pattern exists today

- `reboot` (`tools/gm/provider.py` 425-440): the same shape, its
  `wait_new_healthy` outside the guard, status left `rebooting`.
- The rollback branch of `resize`: `running_containers` and the second
  `wait_new_healthy` are unguarded too.

---

## Spec and intent

- Specs and decisions: v1.1 master spec (`specs/versions/v1.1/master-spec.md`),
  Fogbank resize, live fit and rollback; `specs/versions/v1.1/fogbank-interfaces.md`
  (statuses, outcomes). The spec states the rollback and the provider's
  restart recovery; it is silent on Docker failing during a change.
- Intent records: none checked.
- Verdict: **code bug** for the stuck in-flight status (every other path
  settles it); what outcome a Docker outage mid-change should report
  (`internal error` or a named failure) is a **spec gap** for the spec's
  owner.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Low: needs the Docker daemon to restart or refuse during a change's health wait (a host upgrade, a daemon crash) |
| Impact | Medium: the server reads `modifying` for the rest of the game, no drift or sampling for it, the type label possibly the new type on a server that never turned healthy |
| Detectability | Medium: `internal error` in the events and a traceback in the provider's journal; the stuck status is visible in `gmctl provider status` |
| Current mitigation | restarting the provider unit runs `recover_statuses`, which settles the status |

---

## Recommended fix

**Short term:** in `resize` and `reboot`, wrap the health wait (and the
rollback) so any exception settles the status the way the earlier guard
does (`available` if `healthy_now`, else `failed`, itself guarded against
Docker still being down) before re-raising.

**Medium term:** on a Docker error during the wait, keep polling until the
health timeout (a daemon restart is usually back within seconds) before
deciding healthy, rolled back or failed; or let the loop re-run
`recover_statuses` for a server left in flight with no request running.

**Long term:** the spec names the outcome of a change cut by the host's
Docker, so players read a stated failure rather than `internal error`.

**Test:** a unit test in `tools/tests/test_provider.py` (or its fake-docker
harness) where `running_containers` raises `DockerError` during the wait:
the status ends `available`/`failed`, never in flight.

---

## Extra data

- Gate log: the v1.3 wave 3 gate's `provider.log` (7 checks failed); the
  archive and bastion containers were gone after the daemon restart ("no
  running container of service ..."), which is Docker's restart, not the
  provider.
- Rerun of `provider-stack-test` alone on the same commit, 2026-12-09
  06:42 UTC, game `v11test-provider-8lsymq`: all checks passed, the
  rollback step `failed: rolled back` as expected (268 s).

---

## References

- `tools/gm/provider.py` 316-335 (`wait_new_healthy`, `healthy_now`),
  380-421 (`resize`), 425-440 (`reboot`), 795-807 (`recover_statuses`)
- `tools/gm/requests.py` 469-481 (`run`, `internal error`)
- `tools/gm/docker.py` 130-141, 270-274
- `tools/tests/provider-stack-test.sh` 241-255 (the rollback step)
- `specs/versions/v1.1/master-spec.md`, `specs/versions/v1.1/fogbank-interfaces.md`

---

## Change log

- **2026-12-09**: filed (v1.3 wave 3 gate, provider-stack-test failure traced to a Docker daemon upgrade mid-test).
