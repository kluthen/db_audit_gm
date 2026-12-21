#!/bin/sh
# Plants pg-etl-swallowed-exceptions on the target node (runs there as
# root, after the data load): rpt.load_product_sales() replaced by a
# version whose per-line block ends in WHEN OTHERS THEN NULL, and
# $FAULT_BAD_ROWS lines (3 by default) landed in stg.order_lines without a
# category, which rpt.product_sales_daily refuses. The lines are old
# (a few days back, one a day), numbered from 9000000001, with a product
# of the shop each. Idempotent: the function is replaced again, a line
# landed twice stays one. The function keeps its owner and grants
# (CREATE OR REPLACE). As postgres over the node's own socket; fails,
# PostgreSQL's error on stderr, when the module's material is not there.
set -eu
DB=${FAULT_DATABASE:-reporting}
ROWS=${FAULT_BAD_ROWS:-3}
case $ROWS in [1-9]) ;; *) echo "FAULT_BAD_ROWS must be a number from 1 to 9 ($ROWS)" >&2; exit 1 ;; esac
case $DB in *[!a-zA-Z0-9_]*|'') echo "FAULT_DATABASE is not a plain database name ($DB)" >&2; exit 1 ;; esac
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d "$DB" -v rows="$ROWS" >/dev/null <<'SQL'
SET ROLE reporting;

-- A bad line must not hold up the whole night's load: each line is
-- published in a block of its own, and one the table refuses is left for
-- later.
CREATE OR REPLACE FUNCTION rpt.load_product_sales()
RETURNS bigint
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
AS $$
DECLARE
    tz       text;
    landing  date;
    lo       timestamptz;
    hi       timestamptz;
    run      bigint;
    n_landed bigint;
    n_loaded bigint := 0;
    line     record;
BEGIN
    SELECT timezone INTO STRICT tz FROM rpt.business_settings;
    landing := (now() AT TIME ZONE tz)::date - 1;
    lo := landing::timestamp AT TIME ZONE tz;
    hi := (landing + 1)::timestamp AT TIME ZONE tz;

    INSERT INTO rpt.etl_runs (job, started_at, watermark)
    VALUES ('load-product-sales', clock_timestamp(), hi)
    RETURNING id INTO run;

    INSERT INTO stg.order_lines (line_id, order_id, product_id, category, quantity, line_total,
                                 created_at, landed_at)
    SELECT l.id, l.order_id, l.product_id, p.category, l.quantity, l.line_total,
           l.created_at, clock_timestamp()
      FROM src.order_line_details l
      LEFT JOIN src.products p ON p.id = l.product_id
     WHERE l.created_at >= lo AND l.created_at < hi
    ON CONFLICT (line_id) DO NOTHING;
    GET DIAGNOSTICS n_landed = ROW_COUNT;

    FOR line IN SELECT s.line_id, s.product_id, s.category, s.quantity, s.line_total, s.created_at
                  FROM stg.order_lines s
                 WHERE s.loaded_run IS NULL
                 ORDER BY s.line_id
    LOOP
        BEGIN
            INSERT INTO rpt.product_sales_daily AS d (day_local, product_id, category, units, revenue, run_id)
            VALUES ((line.created_at AT TIME ZONE tz)::date, line.product_id, line.category,
                    line.quantity, line.line_total, run)
            ON CONFLICT (day_local, product_id) DO UPDATE
               SET units = d.units + excluded.units, revenue = d.revenue + excluded.revenue,
                   category = excluded.category, run_id = excluded.run_id;

            UPDATE stg.order_lines SET loaded_run = run WHERE line_id = line.line_id;
            n_loaded := n_loaded + 1;
        EXCEPTION WHEN OTHERS THEN
            NULL;
        END;
    END LOOP;

    UPDATE rpt.etl_runs
       SET finished_at = clock_timestamp(), rows_read = n_landed, rows_written = n_loaded
     WHERE id = run;
    RETURN n_loaded;
END
$$;

-- Lines the shop sold of products not yet categorised, landed as found.
INSERT INTO stg.order_lines (line_id, order_id, product_id, category, quantity, line_total,
                             created_at, landed_at)
SELECT 9000000000 + g, NULL, g, NULL, 1 + g, (1 + g) * 19.90,
       date_trunc('hour', now()) - make_interval(days => 2 + g), now()
  FROM generate_series(1, :rows) AS g
ON CONFLICT (line_id) DO NOTHING;
SQL
echo "rpt.load_product_sales() swallows the errors of its per-line block; $ROWS landed lines wait without a category."
