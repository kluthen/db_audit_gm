"""Skerrow Ferries' nightly settlement (settle-payments, at 02:00): the
office manager's script, run by the scheduler as settle(conns, options, log).
`conns["ferries"]` is the bookings database as settlement, autocommit off.

1. The night to settle: the company's day before, in options["timezone"].
2. The season's payments, read whole with the card each was captured on
   (from the card provider's response): after a card was charged twice in
   the summer, the accountant asked that every capture be checked against
   every other one by the provider's reference and the card's fingerprint.
   The script keeps them all in memory, one dictionary per payment, so its
   memory grows with the season: about 360 MiB at 120 000 payments.
3. The night's payments, by route of the booked sailing: one settlement row
   per route, "check" when one of its captures has a duplicate, else
   "settled". One commit.

Returns the rows it wrote. Imports nothing but the standard library.
"""

import datetime


def settle(conns, options, log):
    db = conns["ferries"]
    zone = options.get("timezone") or "UTC"

    with db.cursor() as cur:
        cur.execute("SELECT (now() AT TIME ZONE %(zone)s)::date - 1", {"zone": zone})
        (night,) = cur.fetchone()
        start = datetime.datetime.combine(night, datetime.time())
        cur.execute("SELECT id, route_id FROM sailings")
        route_of = dict(cur.fetchall())

        # Every payment of the season, with the card from the provider's response.
        cur.execute("SELECT p.id, p.booking_id, p.amount, p.provider_ref, p.captured_at,"
                    "       p.captured_at AT TIME ZONE %s,"
                    "       p.provider_response #> '{payment_method_details,card}',"
                    "       b.sailing_id, b.status, b.customer_email"
                    "  FROM payments p JOIN bookings b ON b.id = p.booking_id"
                    " ORDER BY p.id", (zone,))
        payments = []
        for row in cur:
            pid, booking, amount, ref, captured, local, response, sailing, status, email = row
            card = {k: v for k, v in (response or {}).items()
                    if k in ("brand", "last4", "exp_month", "exp_year", "country", "fingerprint")}
            payments.append({
                "id": pid, "booking": booking, "amount": amount, "ref": ref,
                "captured": captured, "local": local, "sailing": sailing,
                "status": status, "email": email, "card": card,
                "fingerprint": card.get("fingerprint"),
            })
    log(f"read {len(payments)} payments of the season")

    by_ref, by_card = {}, {}
    for p in payments:
        by_ref.setdefault(p["ref"], []).append(p)
        key = (p["fingerprint"], p["amount"], p["sailing"])
        by_card.setdefault(key, []).append(p)

    end = start + datetime.timedelta(days=1)
    routes = {}
    for p in payments:
        if not start <= p["local"] < end or p["status"] == "cancelled":
            continue
        route = route_of[p["sailing"]]
        count, amount, check = routes.get(route, (0, 0, False))
        duplicate = len(by_ref[p["ref"]]) > 1 or \
            len(by_card[(p["fingerprint"], p["amount"], p["sailing"])]) > 1
        routes[route] = (count + 1, amount + p["amount"], check or duplicate)

    with db.cursor() as cur:
        for route, (count, amount, check) in sorted(routes.items()):
            cur.execute("INSERT INTO settlements (night, route_id, bookings, amount, status, settled_at)"
                        " VALUES (%(night)s, %(route)s, %(bookings)s, %(amount)s, %(status)s, now())"
                        " ON CONFLICT (night, route_id) DO UPDATE"
                        "    SET bookings = excluded.bookings, amount = excluded.amount,"
                        "        status = excluded.status, settled_at = excluded.settled_at",
                        {"night": night, "route": route, "bookings": count, "amount": amount,
                         "status": "check" if check else "settled"})
    db.commit()
    log(f"settled {night.isoformat()}: {sum(c for c, _, _ in routes.values())} payments"
        f" on {len(routes)} routes")
    return len(routes)
