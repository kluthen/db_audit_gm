> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D712 to D724 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D712 (2026-11-26, the driver under the owner's delegation, "i'll
  let you adjudicate on the rest"; form by spec-writer): the GM's
  requests look like the customer's own.** A player must not tell a
  planted change from the customer's history, by a label or its
  absence; the state file is player-readable, so it, not only the
  pages, holds a GM request as a console one (`params` of one setting
  as `set-param`). Closes O331. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#82-pages)
  6.11, 8.1, 8.2; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 4.1, 5.1, 7; [build plan](versions/v1.1/build-plan.md) chunks 7, 8, 10.
- **D713 (2026-11-26, the driver under the owner's delegation for G4;
  form by spec-writer): no `systemd` on the bastion, by naming
  `systemd-standalone-sysusers` in its install.** G4's chunk 8 preflight
  found `systemd` already in 0.9.0 (openssh-server's `systemd |
  systemd-standalone-sysusers | systemd-sysusers`), so 8.3's assert would
  fail as built; option (b) keeps `systemd` and `libsystemd-shared` out and
  the assert as written. Fallback: if sshd or the stack test breaks under
  (b), chunk 8 stops, and (a), keeping `systemd` and rewording the assert,
  comes to spec-writer. With it: the build's floors and `visudo -c`, and the
  bastion's `brick.yaml` and `docs/gm.md` in chunk 8's Files. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3;
  [build plan](versions/v1.1/build-plan.md) chunk 8.
- **D714 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 1): a provider fault's sealed check gets figures, not the
  provider's files.** `gmctl check` reads the label and the current
  events and usage files on the GM side and hands the check the figures;
  the checks are POSIX shell, ill-suited to parse JSON lines, and the
  lines outgrow an environment variable. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#103-a-fault-planted-by-the-provider)
  10.3; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.1, 10.2; [build plan](versions/v1.1/build-plan.md) chunk 9.
- **D715 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 2): the capacity check runs where the job runs, through
  `sealed_check.on`,** as a script's `on` (D459); its judged moment is
  raised to the type's change, and a completed run is "without an
  out-of-memory kill". This keeps 10.5's `postgres` servers, whose job
  runs on a scheduler node. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#103-a-fault-planted-by-the-provider)
  10.3; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.4, 10.6; [build plan](versions/v1.1/build-plan.md) chunks 9, 11.
- **D716 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 3): types compare by CPU and memory, and the oversized check
  waits for one closed hour at the new type.** Peak CPU and memory under
  90% with no kill, else present; too soon before an hour closes. The
  target is the instance's `target` parameter, as the format has it.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults)
  10.2, 10.5; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.3, 10.5.
- **D717 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 4): the capacity signature needs no new history kind.** A
  `counter_per_call` on the node-health companion's
  `node_health_memory_oom_kills_total`, one per run of the job's key,
  already scraped wherever a Prometheus watches the server. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults) 10.5;
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3) 10.7.
- **D718 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes, chunk 9's finding): a server has no swap.** Docker gives a Swarm
  service as much swap as its memory, so a job died only near twice its
  type's memory, on a host with swap alone: the figures stopped being the
  cgroup's own, and a fault's fix depended on the host. Swap 0 on servers
  only, set after a zero-replica deploy (a stack file can't), built by
  inserted chunk 12. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#63-types)
  6.3, 6.8, 6.9, 12; [build plan](versions/v1.1/build-plan.md) chunks 11, 12.
  **Amended by D724**: the mechanism (`service update` cannot set it).
- **D719 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): a fake game refuses a `managed-db` server that archives or
  preloads `pg_cron`,** at the deployment's hold, with the fill's
  message, before any `ALTER SYSTEM` reaches it. No v1.1 scenario has
  one; the hold has no other means there. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [build plan](versions/v1.1/build-plan.md) chunk 12.
- **D720 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): 7.6 lists files only when the seed turns file logging on,** and
  the example's `bookings` seed carries the brick's logging block
  (`fixture-fogbank`'s has the collector off). Now in: [v1.1 master spec](versions/v1.1/master-spec.md#76-logs)
  7.6, 12; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D721 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): chunk 8's console and CLI choices confirmed as built:** a
  fifth form, download a log file (access model 5 already allows it);
  the forms in a "Requests" section before the events; resize offering
  the ladder but the current type; a 3 s refresh with no limit; exits
  0/1/2. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3, 8.4.
- **D722 (2026-11-27, the driver's ruling at chunk 9's resume; form by
  spec-writer): `capacity-undersized-server` fixes its job at 02:00,**
  `tail_covers` being a literal `"HH:MM"` in a fault definition, as
  `scheduler-batch-at-peak` fixes 12:00. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults)
  10.5, 12, 19; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D723 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): the capacity fault's `runner` stays checked against
  `applies_to` only (W3 §10.6 as written); its check tests the runner
  first,** so a `postgres` runner fails the setup's early check, not the
  evaluation after the players' fix. No new loader rule for one fault.
  Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#104-the-capacity-check-capacity-undersized-server)
  10.4; [build plan](versions/v1.1/build-plan.md) chunk 12.
- **D724 (2026-11-27, spec-writer under the owner's delegation, chunk
  12's stop): a server's swap is set through the Engine API, gmctl's one
  direct call.** `docker service update` drops `--memory-swap`, so
  `start_servers` sends each server's spec back with `SwapBytes` 0 and
  its replicas over `docker system dial-stdio`, then reads it back; the
  CLI's resize, rollback and scale keep it. It needs Engine 29.0 (API
  1.52) on the manager and the servers' hosts, else the game is refused.
  Rejected: creating servers with `docker service create`, which would
  repeat the stack's networks, configs, secrets and namespace label as
  flags. Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#11-a-servers-swap)
  §11; [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9;
  [build plan](versions/v1.1/build-plan.md) chunk 12.
