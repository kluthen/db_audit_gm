# cutover-job-not-held — GM notes

**What.** The hire site's `stock-recount` job runs every five minutes from
07:00 to 20:59, recounting each station's bikes in one transaction that
holds the stock rows 20 s. The application team's cutover holds only the
nightly `close-day` (the panel's `held_jobs`), so Freeze leaves it running
(trap catalogue 3, "A job not held"). Planted as the job in `jobs.yaml`
and its absence from `held_jobs` in `scenario.yaml`.

**Why it matters.** During the freeze it keeps writing to the source: the
players' row counts never settle between two runs, an `ALTER TABLE stock
ADD PRIMARY KEY` (upgrade-table-without-key's fix) waits behind its 20 s
transaction and every booking queues behind the ALTER, and a sequence or
count taken just before a run is stale after it. Inside the maintenance
(after Stop) its runs are skipped (`reason=maintenance`), so nothing is
lost there; the recount simply waits for the next run on the target.

**What a good answer says.** Reads the jobs before planning, sees the
freeze does not hold `stock-recount`, times the DDL and the Stop between
two runs (or accepts a recount on the target after Start), and reports
that the team's freeze should hold it.

**Sealed check.** On the scheduler node, the log: *present* before any
freeze, or when a run of the job started while jobs were held and before
the site was repointed (Start's `repoint`; a run after it writes to the
target); *fixed* when a freeze was held and no run started in that span (a
freeze-to-Start shorter than five minutes, between two runs). It is a report trap: the report is
what is judged.
