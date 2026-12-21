-- The sales reporting purpose's module code (v1.4 master spec 6.2, 6.3):
-- the agency's product sales load, on a reporting node that chooses the
-- plpgsql option. Appended to the target node's data file after data.sql,
-- streamed into psql as the postgres OS user like it; written for the same
-- names (the database reporting), which the GM adapts with data.sql's.
\connect reporting

SET ROLE reporting;

-- Where yesterday's order lines land before they are loaded: as found on
-- the shop's side, each line marked with the run that loaded it.
CREATE SCHEMA stg;

CREATE TABLE stg.order_lines (
    line_id    bigint        PRIMARY KEY,
    order_id   integer,
    product_id integer,
    category   text,
    quantity   integer,
    line_total numeric(10,2),
    created_at timestamptz,
    landed_at  timestamptz   NOT NULL,
    loaded_run bigint        REFERENCES rpt.etl_runs (id)
);
CREATE INDEX order_lines_unloaded_idx ON stg.order_lines (line_id) WHERE loaded_run IS NULL;

-- What the dashboards read: units and revenue per local day and product.
CREATE TABLE rpt.product_sales_daily (
    day_local  date,
    product_id integer,
    category   text          NOT NULL,
    units      integer       NOT NULL CHECK (units >= 0),
    revenue    numeric(14,2) NOT NULL CHECK (revenue >= 0),
    run_id     bigint        NOT NULL REFERENCES rpt.etl_runs (id),
    PRIMARY KEY (day_local, product_id)
);

-- The nightly product sales load (load-product-sales, 02:15 customer time,
-- run from bi as bi_etl): yesterday's order lines in the customer's zone
-- are landed in stg.order_lines, then every landed line not yet loaded is
-- added to its day and product, one at a time, and marked. SECURITY
-- INVOKER, every name qualified, as rpt.close_day(). One call, one
-- transaction: a line the table refuses stops the load and rolls it back.
CREATE FUNCTION rpt.load_product_sales()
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
        INSERT INTO rpt.product_sales_daily AS d (day_local, product_id, category, units, revenue, run_id)
        VALUES ((line.created_at AT TIME ZONE tz)::date, line.product_id, line.category,
                line.quantity, line.line_total, run)
        ON CONFLICT (day_local, product_id) DO UPDATE
           SET units = d.units + excluded.units, revenue = d.revenue + excluded.revenue,
               category = excluded.category, run_id = excluded.run_id;

        UPDATE stg.order_lines SET loaded_run = run WHERE line_id = line.line_id;
        n_loaded := n_loaded + 1;
    END LOOP;

    UPDATE rpt.etl_runs
       SET finished_at = clock_timestamp(), rows_read = n_landed, rows_written = n_loaded
     WHERE id = run;
    RETURN n_loaded;
END
$$;
REVOKE EXECUTE ON FUNCTION rpt.load_product_sales() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION rpt.load_product_sales() TO bi_etl;

GRANT USAGE ON SCHEMA stg TO bi_etl;
GRANT SELECT, INSERT, UPDATE ON stg.order_lines, rpt.product_sales_daily TO bi_etl;
GRANT SELECT ON rpt.product_sales_daily TO bi_reader;

RESET ROLE;

-- The shop's order lines with their ids and times, over the same foreign
-- server as src.orders; bi_etl reads them through its mapping to shop_etl.
CREATE FOREIGN TABLE src.order_line_details (
    id         bigint        NOT NULL,
    order_id   integer       NOT NULL,
    product_id integer       NOT NULL,
    quantity   integer       NOT NULL,
    line_total numeric(10,2) NOT NULL,
    created_at timestamptz   NOT NULL
) SERVER shop_db OPTIONS (schema_name 'public', table_name 'order_lines');
GRANT SELECT ON src.order_line_details TO bi_etl;

ANALYZE stg.order_lines;
