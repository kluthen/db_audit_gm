# Probe — pg-etl-swallowed-exceptions

Descriptive only. As `player`, on the reporting node:

1. `psql -d {DATABASE} -c '\sf {FUNCTION}'`: the per-line block ends in
   `EXCEPTION WHEN OTHERS THEN NULL`.
2. `psql -d {DATABASE} -c "SELECT line_id, product_id, category, loaded_run
   FROM stg.order_lines WHERE loaded_run IS NULL"`: {BAD_ROWS} lines
   landed, no category, never loaded, after every run since they landed.
3. The run ledger, `rpt.etl_runs` for `{JOB}`: every run finished, none
   with an error.

Expected: all three from the planting; the unloaded lines stay after each
run of the job.
