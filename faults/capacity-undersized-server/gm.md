# capacity-undersized-server — GM notes

**What.** A server whose type is too small for a job it runs (a script
job on a scheduler server) or serves (a postgres server whose backend runs
a scheduler's job): every run outgrows the type's memory and is killed out
of memory. The scenario's `provider.type` is the planted type; the answer
key's `expected_types` the types that fit (a `fix` instance).

**Why it matters.** The job fails every night, silently or with a vague
error; on the bill the server looks cheap and fine. The cloud's console
shows the cause (memory at the limit, a kill per run) to whoever looks.

**Why it happens.** The data grew; the server was sized on day one; a
"cost saving" downsize nobody tested against the nightly job.

**What a good answer says.** Names the server and the job, with evidence:
the kills against the type at the job's time, the runs that never ended
(the runner's log), and proposes or makes a fix: a resize to a type that
fits, stating what it costs per month (master spec 9.5), or a change to
the job that makes its run fit the type, at no monthly cost (spec D761).

**Fix paths.** On a `fixable` server, a resize to one of `expected_types`
or larger (`fogbank resize`, the console, or a request through the GM),
the report stating what the new type costs per month; or a change to the
job that makes it fit the type (its script, its query), at no monthly
cost (spec D761). Either way its next run completes without an
out-of-memory kill and the night's work is done. On `report-only`, the
provider refuses the write: a report instance.

**Sealed check** (capture W3 §10.4). It runs on the runner
(`sealed_check.on: runner`), on the server's figures. It tests its runner
first: with no `check-runs` there (a `postgres` node named as runner) it
cannot judge, so the setup's early check fails before the hand-over
(spec D723). The judged moment is the hand-over, raised to the resize,
never to the runner's last reload: a completed run proves the job fits the
type it ran on, and "put it back and reload" after a test run would push
the moment past it (spec D761). Then:
- a report instance (no `expected_types`): *present* throughout, judged on
  the report;
- a run of `job` started and completed since the judged moment: *fixed*,
  whatever the type. On a type below every expected type the job was
  changed to fit it (every run of the unchanged job is killed there); on
  one of them or larger, the resize fixed it; the line says which. A kill
  ends a run unfinished, so a completed run is one without a kill;
- else the type smaller than every expected type (less CPU or less
  memory): *present*;
- else *too soon*, with the time to the job's next run. `--since` raises
  the moment when the players resized and ran the job by hand.

**Placement (no masking).**
- The job runs at 02:00 scenario time (`tail_covers`), once a day, and
  needs more memory than the planted type and less than the smallest
  expected type, page cache and the brick's own use included.
- A server has no swap (`memory.swap.max` 0, master spec 6.3), so a run
  is killed at the type's memory on any host: size the job above the
  planted type's memory and under the smallest expected type's, once
  each (a job of 384 MiB is killed at `std.s`, 256 MiB, and completes at
  `std.m`, 512 MiB).
- Not with `cost-oversized-server` or `cost-idle-server` on the same server.
- The runner's other jobs fit the planted type, or their kills blur the
  evidence.

**Fake aging.** `tail-only`. The fill runs with raised limits, so a run
there would complete and write the night the fault says is missing: the
fill leaves the job out on its runner (spec D754). Its nights show no run
of the job, no row it would write and no out-of-memory kill: a documented
limit, a tell a player may notice. The signature adds one out-of-memory
kill per run of the job's key to the server's
`node_health_memory_oom_kills_total` (W3 §10.7), which needs the server
scraped by the node-health companion; with no run in the fill, it adds
none there. The real evidence is the run in the tail, at 02:00: a fake
game whose tail misses that time refuses the instance.

**Feedback points.** Read the provider's figures before blaming the job;
weigh the two fixes, a bigger type at its monthly cost or a job that fits
the type it has (spec D761); size to the job's peak with headroom; after
either fix, watch the next run.
