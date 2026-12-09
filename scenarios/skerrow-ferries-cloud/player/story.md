# Skerrow Ferries

Skerrow Ferries runs two boats, the *MV Skerrow Isle* and the *MV Lunna*,
between the mainland harbour of Portmoral and three islands: Skerrow,
Inchvay and Lunna. Six routes, about eleven sailings a day, and a team of
twelve, most of them on the boats and the quays. Travellers book and pay
online, a few hundred bookings a day, busiest in the morning (07:00 to
10:00) and the evening (17:00 to 20:00). The company works in
{{customer_timezone}}: every time of day in this story and in the issues
is in that zone.

## The move to Fogbank Cloud

Until last spring everything ran on one server in the harbour office.
In April a contractor moved it all to **Fogbank Cloud**, a hosting
provider, and left after the move. Nobody at Skerrow Ferries is an
administrator: the office manager looks after "the cloud" between other
jobs, mostly through the Fogbank console.

- **`bookings`** is the bookings database, a PostgreSQL database that
  Fogbank manages for us (a *managed database*): there is no machine to
  log in to, only the database, as the master user `admin`. It holds the
  routes, the sailings, the bookings, the card payments and the nightly
  settlements, in the database `ferries`.
- **`booking-app`** is the web booking application, the vendor's code on
  a Fogbank server. The vendor maintains it: report what you find there
  and propose changes, but do not change it.
- **`settlement`** is a small Fogbank server for the nightly settlement:
  at 02:00 a script matches the day before's card payments to the
  bookings and writes one settlement row per route for the accountant.
  The office manager wrote the script; the server and its jobs are ours
  to change.
- **`old-bookings`** is a Fogbank server running PostgreSQL that the
  contractor set up during the move.

The servers were chosen by the contractor, from Fogbank's price list.

## Money

The board set a budget of **850 € a month** for Fogbank. The bill has
been above it every month since the move, and the board wants to know
why before the next meeting. Fogbank bills by the hour, at the prices on
its **Types and prices** page; the console's **Budget** page shows the
month so far and its forecast.

## What we watch

We watch nothing of our own: the Fogbank console is all we look at, and
only when something seems wrong. The accountant notices a missing
settlement when she opens her spreadsheet in the morning.
