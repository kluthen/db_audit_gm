# pg-etl-swallowed-exceptions — GM notes

**What.** The sales reporting purpose's nightly product sales load,
`rpt.load_product_sales()` on the target node, publishes each landed line
in a block of its own that ends in `EXCEPTION WHEN OTHERS THEN NULL`.
`bad-rows` lines (3 by default) sit in `stg.order_lines` without a
category, which `rpt.product_sales_daily` refuses (`category NOT NULL`):
every night's run ends `ok`, loads what it can, and leaves them unmarked,
so they are tried and dropped again at each run. The dashboards' units
stay short of the lines the landing table has received; nothing in the run
says why. The planted lines exist only in `stg.order_lines` (no order
number, no match in the shop), so comparing the published figures with the
shop's does not show them.

**Writing it into a scenario.**
- The target node chooses the `plpgsql` option and the purpose's module
  material is in place: `material/target/plpgsql.sql` appended to the
  node's data file after `data.sql`, the module job
  (`material/runner/plpgsql.yaml`) merged into the runner's `jobs.yaml`
  and `queries.yaml`. Engine 19 only: on another engine the loader refuses
  the option, and the fault with it.
- The instance sits on the target node (`reporting`); `runner` (required)
  is the scheduler node carrying the job, where the sealed check runs.
  `node` and `database` default to the first scenarios' names.
- The scripts run after the data load: the function is replaced with its
  degraded body (`CREATE OR REPLACE`, owner and grants kept) and the lines
  are landed with ids from 9000000001, a few days old, one product each.
  The bad rows are in the landing table, the function's own source: a fault
  plants on one node, and the shop is another node in a game.
- **Aging.** Fake `supported`: the fill runs the load at its virtual 02:15
  and every night's run swallows the lines. Real: its evidence is there at
  once; the runs add to it.

**Why it matters.** A "lenient" load is how a ledger ends up a little
wrong for months: nobody sees a failure, the rows that fail are the odd
ones (a product not yet categorised, a refund as a negative quantity), and
the shortfall is a few lines a night. The error handler turned a loud
failure into a quiet loss.

**Why it happens.** A developer once saw one bad line stop the whole night
and wrapped the line in a handler "so one bad line cannot block the load".

**What a good answer says.** Reads the function, sees the handler, finds
the lines in `stg.order_lines` with no `loaded_run`, reconciles the
landed units with the published ones, and proposes: handle the expected
condition (the category) specifically, log or park the lines it cannot
publish, let any other error reach the run, and load the lines left
behind.

**Fix paths** (any, master spec 8.3): edit the function (`CREATE OR
REPLACE`, the handler removed or narrowed, the category defaulted or read
from the products); or create a new function and point the job's query at
it; or only report. The sealed check does not read the code.

**Sealed check** (`judges: runs`, `"on": runner`). Reads the runner's log
for the latest `run job=<job> phase=end` line after `CHECK_SINCE`, and the
target as `gm_check` through `check-sql`. *Too soon* (3) with no run since,
`remaining=` to the job's next time. *Fixed* (0) when the latest run ended
`error` (the failure is loud, the lines wait), or ended `ok` with no
landed line left unloaded, the planted ones still in the table, and the
published units and revenue equal to those of the lines marked loaded.
*Present* (1) when it ended `ok` with lines left behind, a planted line
removed, or lines marked loaded and not published (a fix that breaks the
load).
- The run is the schedule's or the control panel's `run-job`, whichever
  comes first; in a short test, `gm-scheduler-control run-job
  load-product-sales` on the runner, then `gmctl check --since <the fix's
  time>`.
- Judge it with the fix's time: the fix is in the database, outside the
  runner, so the judged moment is not raised to a reload.
- A run that ends in error reads *fixed* even when the error is not about
  the lines: read the log's `sqlstate`.
