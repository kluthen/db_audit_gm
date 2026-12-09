# Network overview: Skerrow Ferries

One private network: the Fogbank servers and the harbour office's servers reach each other on it by name; from outside, only the bastion's SSH port and web port are reachable.

You work from `bastion`, your access point.

No dashboard of the estate: the office's Prometheus collects the database's metrics through its PostgreSQL exporter (on the web site, under Sites), and the Fogbank console shows its servers' use.

This is the company's own documentation, kept by its office. The **Your access** column is the game's rule and always exact.

## Summary

| Name | Role | Description | Your access |
|---|---|---|---|
| [bookings](#bookings) | database server | The bookings database, Fogbank's managed PostgreSQL, the move's source. | write (through Fogbank: the parameter set, a reboot, the replication requests) |
| [bookings-home](#bookings-home) | database server | The company's own database server in the harbour office, racked by Portmoral Computing, PostgreSQL 19, empty. | write (`/etc/postgresql`) |
| [booking-app](#booking-app) | application | The web booking application, the vendor's code on a Fogbank server, staying there. | read-only |
| [prometheus](#prometheus) | monitoring | The office's Prometheus, set up after last month's audit, scraping the PostgreSQL exporter. | read-only |
| [exporter](#exporter) | monitoring | The office's PostgreSQL exporter, set up after last month's audit, reading the bookings database. | write (`/etc/postgres-exporter`) |

## Database servers

### bookings

- **Name**: `bookings` (`psql -h bookings -U admin`; no SSH)
- **Role**: database server
- **Description**: The bookings database, Fogbank's managed PostgreSQL, the move's source.
- **System**: Fogbank's (a managed database: no shell)
- **Applications**: PostgreSQL 19; preloaded: pg_stat_statements; options: monitoring
- **Sizing**: Fogbank managed-db server, type `mem.m` (0.5 vCPU, 1 GiB), storage 20G allocated
- **Your access**: write (through Fogbank: the parameter set, a reboot, the replication requests)
- **Activity**: the Fogbank console's server page (`fogbank show bookings`); Prometheus, through the exporter
- **Databases**:
  - `ferries`: the routes, the sailings and their seats left, the bookings and the card payments
- **Fed and used by**:
  - `booking-app`, database `ferries` as `booking_app`: the booking application; reads the routes, sailings, bookings and payments; writes bookings, payments and the seats left
  - `exporter`, database `postgres` as `monitoring`: statistics, as monitoring (pg_monitor)
- **Uses**: none
- **Users**: none
- **Third parties**: none
- **Background tasks**: none
- **Backups**:
  - Fogbank's nightly backups of the managed database, the provider's

### bookings-home

- **Name**: `bookings-home` (`ssh bookings-home`, `psql -h bookings-home`)
- **Role**: database server
- **Description**: The company's own database server in the harbour office, racked by Portmoral Computing, PostgreSQL 19, empty.
- **System**: Debian GNU/Linux 13
- **Applications**: PostgreSQL 19; options: monitoring; report tools: pgbadger; cron
- **Sizing**: CPU 1 (0.5 reserved), memory 1G (512M reserved), disk 2G
- **Your access**: write (`/etc/postgresql`)
- **Activity**: none yet: the exporter does not read it
- **Databases**: none
- **Fed and used by**: none
- **Uses**: none
- **Users**: none
- **Third parties**: none
- **Background tasks**: none
- **Backups**:
  - none

## Applications and APIs

### booking-app

- **Name**: `booking-app` (`ssh booking-app`)
- **Role**: application
- **Description**: The web booking application, the vendor's code on a Fogbank server, staying there.
- **System**: Debian GNU/Linux 13
- **Applications**: the vendor's booking application
- **Sizing**: Fogbank vm server, type `std.s` (0.25 vCPU, 256 MiB), storage 10G allocated
- **Your access**: read-only
- **Activity**: the Fogbank console's server page (`fogbank show booking-app`)
- **Databases**: none
- **Fed and used by**: none
- **Uses**:
  - `bookings`, database `ferries` as `booking_app`: the booking pages, the holds' release and the seats' recount
- **Users**: none
- **Third parties**: none
- **Background tasks**:
  - `release-holds`, */15 * * * * ({{customer_timezone}}): unpaid holds older than thirty minutes released
  - `daily-manifest`, 30 5 * * * ({{customer_timezone}}): the day's crossings and what is sold on them, for the harbour staff
  - `seats-recount`, */5 * * * * ({{customer_timezone}}): the seats and vehicle spaces left on the next two weeks' sailings
- **Backups**:
  - none: it holds no data of its own

## Integration and back-office engines

## Monitoring

### prometheus

- **Name**: `prometheus` (`ssh prometheus`)
- **Role**: monitoring
- **Description**: The office's Prometheus, set up after last month's audit, scraping the PostgreSQL exporter.
- **System**: Debian GNU/Linux 13
- **Applications**: Prometheus 3.16.0
- **Sizing**: CPU 0.5 (0.1 reserved), memory 384M (160M reserved), disk 512M
- **Your access**: read-only
- **Activity**: its own targets page (on the web site, under Sites)
- **Databases**: none
- **Fed and used by**: none
- **Uses**:
  - `exporter`: metrics scrape
- **Users**: none
- **Third parties**: none
- **Background tasks**: none
- **Backups**:
  - none

### exporter

- **Name**: `exporter` (`ssh exporter`)
- **Role**: monitoring
- **Description**: The office's PostgreSQL exporter, set up after last month's audit, reading the bookings database.
- **System**: Debian GNU/Linux 13
- **Applications**: postgres_exporter 0.21.1
- **Sizing**: CPU 0.25 (0.05 reserved), memory 128M (48M reserved), disk 64M
- **Your access**: write (`/etc/postgres-exporter`)
- **Activity**: Prometheus' `postgres` job
- **Databases**: none
- **Fed and used by**: none
- **Uses**:
  - `bookings`, database `postgres` as `monitoring`: statistics, as monitoring (pg_monitor)
- **Users**: none
- **Third parties**: none
- **Background tasks**: none
- **Backups**:
  - none: it holds no data of its own

## Third parties

None: the company's servers are its own and Fogbank's.
