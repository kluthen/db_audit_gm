# Skerrow Ferries

Skerrow Ferries runs two boats, the *MV Skerrow Isle* and the *MV Lunna*,
between the mainland harbour of Portmoral and three islands: Skerrow,
Inchvay and Lunna. Six routes, about eleven sailings a day, and a team of
twelve, most of them on the boats and the quays. Travellers book and pay
online, a few hundred bookings a day, busiest in the morning (07:00 to
10:00) and the evening (17:00 to 20:00). The company works in
{{customer_timezone}}: every time of day in this story and in the issues
is in that zone.

## Fogbank Cloud, and coming home

Last spring a contractor moved everything to **Fogbank Cloud**, a hosting
provider. Last month an audit trimmed the bill: an idle server deleted,
the bookings database made smaller. The board then went further: the
bookings are the company's most precious data, and it wants them on a
server of its own, in the new harbour office, looked after by
**Portmoral Computing**, the town's hosting company.

- **`bookings`** is the bookings database today, a PostgreSQL database
  that Fogbank manages for us (a *managed database*): there is no machine
  to log in to, only the database, as the master user `admin`. It holds
  the routes, the sailings, the seats left, the bookings and the card
  payments, in the database `ferries`. Fogbank backs it up every night,
  and we can turn on its features in the console.
- **`bookings-home`** is our own server, which Portmoral Computing racked
  in the harbour office last week: PostgreSQL 19 and nothing on it yet.
  Portmoral gave you its administrator account and set up a monitoring
  login on it, as on every server they rack; the rest is yours to set up.
- **`booking-app`** is the web booking application, the vendor's code on
  a Fogbank server. **Tarrant Booking Systems**, the vendor, maintains it
  under a contract that runs until next summer: it stays on Fogbank, and
  its team changes its database connection and its password when you ask
  them through the control panel. Report what you find there and propose
  changes, but do not change it.
- **`prometheus`** and **`exporter`** are the harbour office's monitoring,
  set up after last month's audit: a Prometheus, and a PostgreSQL exporter
  that reads the bookings database's statistics for it. The exporter's
  configuration is ours to change.

## Money

The board's budget for Fogbank is **400 € a month**. Fogbank bills by the
hour, at the prices on its **Types and prices** page; a server we no
longer need is billed until it is deleted. Data leaving Fogbank has a
price of its own on that page; Fogbank's documentation explains when it
can be waived.

## What we watch

Prometheus, and the Fogbank console when something seems wrong. The
accountant reads the day's sales in the morning.
