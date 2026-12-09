"""Builder of the fixture's reports.revenue key (master spec 7.1)."""


def build(intensity, options):
    months = int(options.get("months", 1))
    placed = "to_timestamp(placed, 'DD/MM/YYYY HH24:MI')"     # the legacy text column
    sql = (f"SELECT date_trunc('month', {placed}), sum(total) FROM orders "
           f"WHERE {placed} > now() - %(span)s::interval GROUP BY 1")
    return {"statements": [(sql, {"span": f"{months} months"})], "transaction": False}
