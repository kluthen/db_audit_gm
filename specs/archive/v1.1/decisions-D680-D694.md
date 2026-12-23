> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D680 to D694 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D680 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): v1.1 builds its request machinery generically,
  one kind built** (D679's item 1): a request carries a kind; each kind
  has its own spool and root wrapper; the claim protocol, the
  claim-and-state library (`requests.py`) and the renderer pattern are
  kind-agnostic, the provider the first kind. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#85-the-request-spool)
  8.5; [v1.1 build plan](versions/v1.1/build-plan.md) v2 (W2, chunks 5,
  7, 8).
- **D681 (2026-11-24, the driver under the owner's delegation, as
  D680; delegated, the owner may revisit): D648's exposure class
  applies from v1.1's dependency checks on** (D679's item 14): the
  bastion, what its front serves (`/console/` included) and the hosts
  keep full treatment. Writing it in `.tech` stays security-advisor's.
  Now in: [v1.1 build plan](versions/v1.1/build-plan.md) ("Read
  first", G4).
- **D682 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): pgBadger's Perl XS dependencies
  (`libjson-xs-perl`, `libtext-csv-xs-perl`), on `postgres` and on
  `bastion` from 0.9.0, accepted until a Debian 13 fix or 2027-02-01,
  whichever comes first:** JSON::XS is used to encode only, Text::CSV_XS
  reads PostgreSQL's own csvlogs as `player`, across no privilege
  boundary; trixie has no fix. The `.tech` note is security-advisor's,
  at the wave gates. Now in: [v1.1 master spec](versions/v1.1/master-spec.md)
  11; [build plan](versions/v1.1/build-plan.md) G4.
- **D683 (2026-11-24, as D682; delegated, the owner may revisit):
  `fcgiwrap` runs as `www-data`, never root;** the form handler submits
  through `gm-fogbank-request` by sudo, as the CLI does. Unix socket
  0660 `root:www-data` out of `player`'s reach, never TCP; a fixed
  `SCRIPT_FILENAME`; `spawn-fcgi` with it, no `systemd`. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3, 8.5;
  [access model](versions/v1.1/access-model.md) 8; build plan chunk 8.
- **D684 (2026-11-24, as D682; delegated, the owner may revisit):
  `sudo` on the bastion despite `player`'s empty password (D675, PAM
  `nullok`):** the sudoers file holds only `NOPASSWD` lines for the
  wrappers, for `player` and `www-data`; `player` is never in the `sudo`
  group; the stack test asserts `sudo -n -l` as `player` lists only the
  wrapper. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#85-the-request-spool)
  8.5; [access model](versions/v1.1/access-model.md) 8; build plan
  chunk 8.
- **D685 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): v1.1's and v1.2's "behind the tools password"
  corrected to D675's open front:** the console and the panel are on
  the open front like every site; their write actions are the players'
  own, held to `write_policy` and the provider's checks; the master
  user's password is on the home's Access section. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#81-where-the-console-sits)
  7.2, 8.1; [v1.1 access model](versions/v1.1/access-model.md) 3, 5, 9;
  [planes-and-access.md](planes-and-access.md#fogbank-cloud-from-v11).
- **D686 (2026-11-24, the driver under the owner's delegation, as D685;
  delegated, the owner may revisit): O329 closed with its default:**
  anyone reaching the bastion's ports acts as a `player`, before the
  hand-over too, accepted on the trust line (D13); the ports are reached
  from the playground's network only, never published beyond it.
  Closes O329. Now in:
  [planes-and-access.md](planes-and-access.md#credentials-and-the-way-in-d31);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release).
- **D687 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit; found by chunk 2): the bill's formulas stand**
  (the calendar-month period, the price per 730-hour month); 1 014 € is
  the example's monthly bill, and its forecast at hand-over is 9.3's,
  1 000.11 € in November with the hand-over on the 24th at 14:00
  (spend 786.20 €). G5 checks that figure. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario)
  12, 14 item 7; [build plan](versions/v1.1/build-plan.md) measurements;
  the example's `gm/notes.md`.
- **D688 (2026-11-24, spec-writer under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit; found by chunk 3): `fogbank_admin_password` only
  in a game with a `managed-db` server,** through a brick secret's
  condition `only_with_provider_kind`, as `only_with_role`; the
  `postgres` and `bastion` bricks declare it. It stays handed over: it
  is `admin`'s, the players' master user (7.2, D685), not the
  provider's. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2, 11; [build plan](versions/v1.1/build-plan.md) chunks 4, 6, W2.
- **D689 (2026-11-24, spec-writer, delegated as D688; chunk 3's
  measurement): `pg_cron` off the extension allowlist in v1.1,** with
  its preload and `cron.*` settings: `admin` can schedule into a
  database it doesn't own. No v1.1 scenario relies on it. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#75-extensions) 7.2,
  7.4, 7.5, 7.8, 14 item 5; build plan chunk 7.
- **D690 (2026-11-24, spec-writer, delegated as D688):
  `cron.enable_superuser_jobs` never modifiable,** with
  `cron.database_name` and `cron.use_background_workers`, should
  `pg_cron` return: superuser jobs are the provider's. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#74-the-parameter-set)
  7.4; build plan chunk 7 (`model.py`'s `NEVER_MODIFIABLE`).
- **D691 (2026-11-24, spec-writer, delegated as D688): how `admin` owns
  the application databases:** `load-data` on a `managed-db` server
  alters each of `data.databases` to `OWNER TO admin` and grants it the
  data files' roles `WITH ADMIN OPTION`, as their creator. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2; access model 3; build plan chunk 7; the example's background.
- **D692 (2026-11-24, spec-writer, delegated as D688): a managed
  server's roles checked at `load-data`,** which stops, naming the
  node, when `admin` or `fogbank_admin` is missing; the loader and
  `fit` cannot see a volume. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2; build plan chunk 7.
- **D693 (2026-11-24, spec-writer, delegated as D688): `admin` taking
  the GM's two reserved slots is a known limit of v1.1;** removing
  `pg_use_reserved_connections` would rebuild `postgres` 0.6.0 for a
  rare case. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#73-the-roles) 7.3.
- **D694 (2026-11-24, the driver under the owner's delegation, as
  D688; delegated, the owner may revisit): the fill on a `managed-db`
  server** writes its `ALTER SYSTEM` settings as GM-marked lines of the
  provider's include through `managed.py`'s writer, removed before the
  hand-over. Closes O330; clears G6. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [build plan](versions/v1.1/build-plan.md) chunk 7, G6.
