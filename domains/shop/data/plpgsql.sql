-- The shop's module code (v1.4 master spec 6.2, 6.3): the triggers and
-- the definer functions Tarnbeck's developers keep in the shop's
-- database, loaded on a node that chooses the plpgsql option, after the
-- schema, the load and the derivation. Run in the shop's database as the
-- postgres OS user, like load.sql; the objects are the shop role's.
SET ROLE shop;

-- --- Orders: the touch and the status history ---------------------------------

-- Whoever updates an order without saying when gets the time of the change.
-- The warehouse's status update and the noon invoicing set updated_at
-- themselves; the back office's one-off corrections do not.
CREATE FUNCTION public.orders_touch_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public, pg_temp
AS $$
BEGIN
    IF NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at THEN
        NEW.updated_at := now();
    END IF;
    RETURN NEW;
END
$$;
REVOKE EXECUTE ON FUNCTION public.orders_touch_updated_at() FROM PUBLIC;

CREATE TRIGGER orders_set_updated_at
    BEFORE UPDATE ON public.orders
    FOR EACH ROW EXECUTE FUNCTION public.orders_touch_updated_at();

-- Who moved an order from one status to the next, and when; support reads
-- it when a customer asks why an order is still "packed". No foreign key:
-- old orders are archived away, their history stays.
CREATE TABLE public.order_status_history (
    order_id   integer     NOT NULL,
    old_status text,
    new_status text        NOT NULL,
    changed_by text        NOT NULL,
    changed_at timestamptz NOT NULL
);
CREATE INDEX order_status_history_order_id_changed_at_idx
    ON public.order_status_history (order_id, changed_at);
GRANT SELECT ON public.order_status_history TO shop_reports;

-- Definer, so the web shop and the warehouse write the history without
-- holding a privilege on it; changed_by is the login that wrote the order.
CREATE FUNCTION public.orders_log_status()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    INSERT INTO public.order_status_history (order_id, old_status, new_status, changed_by, changed_at)
    VALUES (NEW.id, OLD.status, NEW.status, session_user, now());
    RETURN NULL;
END
$$;
REVOKE EXECUTE ON FUNCTION public.orders_log_status() FROM PUBLIC;

CREATE TRIGGER orders_status_history
    AFTER UPDATE OF status ON public.orders
    FOR EACH ROW WHEN (OLD.status IS DISTINCT FROM NEW.status)
    EXECUTE FUNCTION public.orders_log_status();

-- --- The order page's customs line --------------------------------------------

-- An export order's page shows the customs gateway's latest answer. The
-- web shop's role may not read the declarations (their payload names the
-- customer), so the page asks this function instead.
CREATE FUNCTION public.order_customs_status(p_order_id integer)
RETURNS TABLE (ack_status text, ack_reference text, acked_at timestamptz)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    RETURN QUERY
    SELECT a.status, a.reference, a.received_at
      FROM customs_outbox o
      JOIN customs_acks a ON a.outbox_id = o.id
     WHERE o.order_id = p_order_id
     ORDER BY a.received_at DESC
     LIMIT 1;
END
$$;
REVOKE EXECUTE ON FUNCTION public.order_customs_status(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.order_customs_status(integer) TO shop_app;

-- --- The operations dashboard's backlog ---------------------------------------

-- The orders not yet invoiced, per status, for the dashboard that reads as
-- the monitoring role. Made only where that role exists.
SELECT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'monitoring') AS shop_has_monitoring \gset
\if :shop_has_monitoring
CREATE FUNCTION public.order_backlog()
RETURNS TABLE (status text, orders bigint, oldest_placed_at timestamptz)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    RETURN QUERY
    SELECT o.status, count(*), min(o.placed_at)
      FROM public.orders o
     WHERE o.status <> 'invoiced'
     GROUP BY o.status
     ORDER BY o.status;
END
$$;
REVOKE EXECUTE ON FUNCTION public.order_backlog() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.order_backlog() TO monitoring;
\endif

RESET ROLE;
