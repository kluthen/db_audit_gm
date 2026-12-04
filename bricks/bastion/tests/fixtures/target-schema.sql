-- The shop database's new schema, as the application's new release expects it.

CREATE SCHEMA sales;

CREATE TABLE sales.orders (
    order_id    bigint      PRIMARY KEY,
    placed_at   timestamptz NOT NULL,
    total_cents bigint
);
