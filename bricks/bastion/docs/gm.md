# Bastion brick — GM notes

GM documentation of the `bastion` brick (`brick.yaml`, master spec 9.2
and 14; required sections: spec D56). Never shipped to players. Brick
version 0.11.1, expected to evolve as games are played: 0.11.0 rebuilt
with Debian's fixes (D445). 0.11.0 is 0.10.0 plus the
players' side of leaving Fogbank (v1.3 master spec 6.5, 7, 8; capture W2
§2.9 of `specs/versions/v1.3/interfaces.md`): the request wrapper, the
`fogbank` CLI and the console's server page take `replication-role`,
`drop-replication-role` and `drop-slot`; `fogbank show` and the server
page show a managed server's Replication block (the state's
`managed.replication`); data transfer out's rate (the state's
`transfer_out`, never metered) in `fogbank types`, the console's types
and the budget's "By dimension"; the entrypoint makes `~/panel/`,
`~/panel/app-passwords/` and `~/fogbank/`, `player` `0700`, when absent,
in every game; `/docs/fogbank` (Replication, Leaving Fogbank and the exit
waiver), `/docs/panel` (the password drop) and the player page's "Out of
bounds" (a physical replication command against a managed server). 0.10.0
was 0.9.0 plus the
control panel's side of the bastion (v1.2 master spec 6.6, 6.8; capture
W2 §8.3 to §9 and §12.3 of `specs/versions/v1.2/panel-interfaces.md`;
spec D769, D770, D789): the panel's page at `/panel/` (the s6 service
`panel`), its `panel` CLI, its root wrapper `gm-panel-press` and spool,
`/docs/panel` and `/docs/panel-game`, the scheduled handouts announced on
the home, and v1.1's request front made to serve both kinds; see "The
control panel" under "Web front". A game without the panel's initial
state gets 0.9.0's bastion, the second sudoers line aside. 0.10.0 also
takes a schema mission's handouts (v1.2 master spec 8.3; W3 §16.2; spec
D806): the optional seed files `mapping-v1.md`, in the home and at
`/docs/mapping-v1`, and `legacy-schema.sql` and `target-schema.sql`, in
the home only. 0.9.0 was
0.8.0 plus the
Fogbank console's read side (v1.1 master spec 7.2, 7.6, 8.1 to 8.4, 9.4;
capture W2 §2, §4, §5 and §8): the console at `/console/`, the `fogbank`
CLI's read verbs, `/docs/fogbank`, the managed databases' master user on
Access and in `~/.pgpass`, and pgBadger; and the request path (master
spec 8.3, 8.5; spec D683, D684, D713): the CLI's write verbs and the
console's forms, through the root wrapper `gm-fogbank-request` by `sudo`,
into the request spool the provider claims. A game without Fogbank
servers gets 0.8.0's bastion, `sudo` aside. 0.8.0 was 0.7.0 with the
bastion's access opened (the owner's ruling of 2026-11-23, after the
junior week's first game): SSH and the web front ask for no password,
and the home's Access section lists every credential the players' tools
need.

## Purpose

An SSH bastion on Debian 13 (trixie): OpenSSH 10.0 with the PostgreSQL 19
client tools alongside, in the image
`127.0.0.1:5000/dbagm/bastion:0.11.1`. It fills the role `bastion`: the
players' only way into the game. They log in as `player` with no
password, find the starter pack in their home, and reach the in-game
nodes from there by SSH and `psql`. Its **web front**, on a second port
and with no login, runs in every game (D224): its home is a read-only
page of the starter pack, opening on the Access section (every
credential the players' tools need), and it publishes the topology's
monitoring web interfaces (Prometheus, Grafana) to the players' browsers
when there are any (master spec 7.6; v0.4 master spec 7.3). The GM picks
it for every scenario; nothing on it is part of the game.

The image:

- Debian 13 (`debian:13-slim`), `openssh-server` and `openssh-client`
  (OpenSSH 10.0), PostgreSQL 19 client tools from the PGDG repository
  (`trixie-pgdg`, `postgresql-client-19`, 19.0 at the 0.6.0 build, v0.6
  spec D587; the build asserts the client and libpq at 19 and no other
  major's client), `openssl` (for the players; it hashed the per-game
  passwords until 0.7.0), `nano`, `vim-tiny`, `less`, `procps`.
- `sudo` from Debian (0.9.0, spec D684; gate G4), unpinned, the build
  failing below `SUDO_FLOOR` (1.9.16p2-3+deb13u5): for the request
  wrapper alone (see "Account, paths and write policy"). The build checks
  the rules with `visudo -c`, their two lines, the file `root:root`
  `0440`, that `sudo -l -U player` lists the wrapper alone and that the
  group `sudo` has no member.
- `fcgiwrap` 1.1.0 with `spawn-fcgi` 1.6.6 from Debian (0.9.0, spec D683,
  D713; gate G4), unpinned, `libfcgi0t64` asserted at or above
  `LIBFCGI_FLOOR` (2.4.5-0.1): the console's form handler, run by the s6
  service `fcgiwrap`, never by the package's init script or a systemd
  unit. The install names `systemd-standalone-sysusers`, which meets
  `openssh-server`'s sysusers dependency, so neither `systemd` nor
  `libsystemd-shared` is installed; the build asserts it, and that
  `spawn-fcgi` and `fcgiwrap` are.
- nginx 1.26.3 from Debian's own repository (package `nginx`), the web
  front. Its packaged site, logs and state directories are removed; its
  configuration is written at start-up.
- `cmark-gfm` 0.29.0.gfm.13 from Debian (package `cmark-gfm`, unpinned,
  with `libcmark-gfm0.29.0.gfm.13` and
  `libcmark-gfm-extensions0.29.0.gfm.13`; gate G13), which renders the
  starter pack into the front's page at start-up (D222). The build
  asserts it runs, renders a table with `-e table`, and omits raw HTML.
- `curl` 8.14.1 from Debian (package `curl`, unpinned, installed with
  `--no-install-recommends`; `libcurl4t64` and its libraries with it;
  gate G11.2, accepted by the owner on 2026-11-10 with trixie's unfixed
  curl issues until 2027-02-01 or the next trixie curl security upload),
  the players' HTTP client (access model 4): they call the partners'
  endpoints with the credentials `partners.md` hands over. The build
  asserts `curl --version` runs.
- s6-overlay 3.2.3.2 (x86_64), same archives and SHA-256 as the PostgreSQL
  brick.
- pgBadger from the PGDG repository (package `pgbadger`, unpinned, as in
  the PostgreSQL brick; 0.9.0, v1.1 master spec 7.6, gate G4), with Perl
  in full; its Perl XS dependencies' open issues are accepted until a
  Debian 13 fix or 2027-02-01 (spec D682). The build asserts
  `pgbadger --version` runs and that `render-console` and `fogbank`
  compile.
- Generic: no scenario content, no host key, no secret in the image.
  `player`'s password is empty in the image's `/etc/shadow` (`passwd -d
  player`, 0.8.0); every other account stays locked.

## Placement

- **What gets installed**: a node of its own, from the brick's image. The
  image must be on the engine that runs the game: deployment never pulls
  it (`gmctl deploy` deploys with `--resolve-image never`).
- **Build**: `docker build --pull -t 127.0.0.1:5000/dbagm/bastion:0.11.1 bricks/bastion`.
- **How many**: one per scenario (master spec: the players reach the
  system through a single bastion).
- **Next to which node**: on the manager. Its SSH port and the web
  front's port are published in host mode, never
  through the routing mesh, on the host that runs it, so the players
  connect to that host's address. On a playground of several hosts (master
  spec 7.5 and 10.2, D180) `gmctl fit` places it through the mapping of
  its designed host and `gmctl render` pins it there (`node.hostname ==
  <host>` in the stack file), so its ports open on that host only, never
  on another host's addresses; the routing mesh would have opened them on
  every host, a VPS's public address included. That host must be the
  manager: `gmctl fit` refuses a mapping that places the bastion, or any
  node publishing ports, on another host, and names the `--map` to change.
  The image is unchanged.
- **Across hosts, as tried** (chunk 10b's two-host try, 2026-10-26,
  armenelos plus the VPS; master spec 20): the swarm is bound to the
  hosts' Tailscale addresses (`--advertise-addr`, `--listen-addr` and
  `--data-path-addr` on `tailscale0`); the game's overlay and the
  swarm's ingress carry the MTU option 1230, which Docker reads as the
  outer MTU, so 1180 inside a node, within Tailscale's 1280 (D184); the
  bastion's ports 2222 and 8080 opened on its own host only. `gmctl
  deploy` copies each image a host lacks with `docker save <image> |
  docker --context dbagm-<host> load`, through that host's SSH Docker
  context, never pulled (D181), and skips one held under the same id.
- **Stateful**: yes (`stateful: true`): the player's home (`~/report.md`,
  notes) and the sshd host key. Its volumes `home` and `hostkeys` must
  follow the node if it is replaced; `run` is emptied at each start.
- **Networks**: it must share a network with every node the players reach
  (see "Connections"). Each network a scenario declares renders as
  `<game_id>_<network name>`; v0.2 scenarios declare one network, and the
  scripts refuse a second (master spec 6.3), so it shares it with every
  node.

## Configuration

`brick.yaml` declares one parameter, `web_routes`, and no knobs (`knobs:
[]`): otherwise the scenario's content is the starter pack, and the rest
is per-game secrets.

### The routes parameter `web_routes`

`shape: web-routes`, `default: {}`, `required: false` (capture W1, items 2
and 3). A map from route name to `"<node>:<port>"`, one route per web
interface of the topology, the route name being the upstream's own
`web_path` without its slashes. On the bastion's node in `scenario.yaml`:

```yaml
parameters:
  web_routes: {prometheus: "prometheus:9090", grafana: "grafana:3000"}
published_ports: [{port: 22, default: 2222}, {port: 8080, default: 8080}]
```

- The container gets it as `GM_WEB_ROUTES`: `name=node:port` tokens
  sorted by name, separated by spaces (`grafana=grafana:3000
  prometheus=prometheus:9090`).
- Route `<name>` is served at `/<name>/` on the front, and the path is
  forwarded unchanged: the upstream serves under `/<name>/` itself (its
  brick's `web_path`, through Prometheus' or Grafana's sub-path setting).
- Routes or none, the scenario publishes the front's port, `{port: 8080,
  default: 8080}`, beside SSH's: the front runs in every game (D224), and
  the loader refuses a bastion without it.
- Empty or absent (the default): the front serves the starter-pack page
  alone, with no web-interface section or link and no Grafana row on
  Access; the tools password is generated and mounted all the same.
  v0.3's rule (no route, no front, no second port, no tools password;
  D103) no longer holds.
- The loader checks that each route's node exists and provides a web
  interface on that port with `web_path: /<name>/`, and that every web
  interface of the topology has exactly one route. The entrypoint checks
  the tokens again and fails the container on a malformed one.
- **Cold storage's console** (v0.5, master spec 7.3, spec D363; capture
  W4 item 1): the one route to a third party, as a provider's console the
  customer logs into. Its target is cold storage's hostname, the one its
  `coldstore_manifests` endpoint answers under on the partners' api node,
  on port 8000: `web_routes: {cold-storage: "cold-storage:8000"}`. Render
  passes it as `cold-storage=cold-storage:8000:console`; the front proxies
  only `GET /cold-storage/` (to `/`, the vault's page) and `GET
  /cold-storage/manifests` (to `/manifests`, its query string kept), with
  `Host: cold-storage`; any other path under it, and any other method
  (`POST /cold-storage/shipments`, the upload), answers 404. The loader
  refuses every other third party's node or hostname in `web_routes`.

### Values the GM sets per scenario and per game

| What | Where it lands | Set by |
|---|---|---|
| Starter pack `README.md`, `story.md`, `issues.md` (`seed.files`) | `/opt/gm/starter/`, root `0444`, copied once into `/home/player`, rendered into the page at each start | the scenario's `seed_files`: `{README.md: player/README.md, story.md: player/story.md, issues.md: player/issues.md}` (capture W1-D) |
| Starter pack `data-policy.md` (`seed.files`, `seed.optional`) | `/opt/gm/starter/data-policy.md`, likewise, when mapped | a scenario with `governance:` maps it to its policy file, `data-policy.md: player/data-policy.md` (v0.4 master spec 11.5); one without maps none, and the bastion copies and shows none (v0.4 capture W1 item 4) |
| Starter pack `partners.md` (`seed.files`, `seed.optional`; v0.5) | `/opt/gm/starter/partners.md`, likewise, when mapped, each `{{credential:<name>}}` replaced in the home's copy and on the page | a scenario with partners maps it, `partners.md: player/partners.md` (master spec 6.2, 7.3) |
| Starter pack `data-register.md` (`seed.files`, `seed.optional`; v0.5) | `/opt/gm/starter/data-register.md`, likewise, when mapped | a scenario with `governance.register` maps it to the register handout, `data-register.md: player/data-register.md` (master spec 13.2), unless a planted fault leaves the register out |
| Secret `http_<name>` (kind `password`, handed over; v0.5) | `/opt/gm/secrets/http_<name>`, root `0400`; read at every start into `partners.md` | render, one per name a `third_parties:` entry lists under `credentials:` (the customer's own credential with that partner; spec D365, D433), the same secret as the partner's endpoint checks; `gmctl status` lists it as "password, handed over" |

| Secret `player_ssh_key` (kind `key-pair`, pair `player_ssh_key`, half `private`) | `/opt/gm/secrets/player_ssh_key`, root `0400` | `gmctl deploy`: an ed25519 key pair whose public half is the database node's `player_ssh_pubkey` |
| Secret `dba_password` (kind `password`, not handed over) | `/opt/gm/secrets/dba_password`, root `0400`; written into `~/.pgpass` and shown on the home's Access section (0.8.0) | `gmctl deploy`: the same secret as the database node's |
| Secret `tools_password` (kind `password`, handed over) | `/opt/gm/secrets/tools_password`, root `0400`; read at every start | `gmctl deploy`, whenever `bastion` is in the topology, in every game (D224). Grafana's administrator password (user `admin`), the same secret as the Grafana node's; no longer the front's password (0.8.0). The bastion shows it on the home's Access section when a route is named `grafana` |
| Secret `fogbank_admin_password` (kind `password`, handed over, `only_with_provider_kind: managed-db`; 0.9.0) | `/opt/gm/secrets/fogbank_admin_password`, root `0400`; read at every start onto the home's Access section and into `~/.pgpass`, one `admin` line per `managed-db` server of the initial state | render and `gmctl deploy`, in a game with a `managed-db` server only (v1.1 master spec 7.2, spec D685, D688; capture W2 §8): the managed servers' master user `admin`, the same Swarm secret as the `postgres` nodes'. The declaration matches `postgres` 0.6.0's, or `game_secrets` refuses the topology |
| Initial state `fogbank_state` (config; 0.9.0) | `/opt/gm/fogbank/initial-state.json`, root `0444`; copied at every start to `/run/fogbank/state.json` | render, in a game with Fogbank servers only (capture W2 §2, spec D699): `local/<playground>/fogbank-state.json`, the state file as render knows it (`accepting: false`, no event, no bill); the provider rewrites the copy from its first loop on |
| Request limits `GM_REQUEST_LIMITS` (0.9.0) | `on` or absent, any other value failing the start; when `on`, `/run/fogbank/request-limits` (root, `0444`, holding `on`) and nginx's limit on the forms (see "The request limits") | render, from the game's `gmctl fit --request-limits on` (default `off`; v1.1 master spec 8.7, spec D727, interfaces §13), in a game with Fogbank servers only, on the bastion alone. The game's option, not the scenario's: kept across a game restart, changed by a new `fit` and `render` |
| Routes `web_routes` | `GM_WEB_ROUTES`, turned into `/run/web-front/nginx.conf` and the page's links at start-up | the scenario's node `parameters` (above) |
| Published ports | the host's ports for container ports 22 and 8080 | the scenario's `published_ports: [{port: 22, default: 2222}, {port: 8080, default: 8080}]`, routes or none |

`dba_password` is the same Swarm secret as the database node's.
`player_ssh_key` is the private half of the database node's
`player_ssh_pubkey`: an unencrypted OpenSSH private key (ed25519).
`dba_password` and `tools_password` are single lines. There is no
`player_password` since 0.8.0: `brick.yaml` no longer declares it, so
`gmctl` neither generates nor mounts it.

### Fixed paths (capture W1-C)

| What | Path | Notes |
|---|---|---|
| Starter pack | `/opt/gm/starter/` | configs `README.md`, `story.md`, `issues.md` and, when mapped, `data-policy.md`, `partners.md`, `data-register.md`, `network-overview.md`, `panel.md`, and (0.10.0, a schema mission's handouts, W3 §16.2) `mapping-v1.md`, `legacy-schema.sql`, `target-schema.sql`, read-only; a scenario with mapping sources maps `mapping-v1.md: player/mapping-v1.md` on its bastion (the loader refuses it otherwise), the two schemas being optional (spec D806). Each copied into `/home/player` once; `mapping-v1.md` rendered at `/docs/mapping-v1`, the `.sql` files never |
| Resolved starter files | `/run/gm/starter/partners.md` | root, `0700` dir: `partners.md` with its credentials written in, the source of the home's copy and of `/docs/partners` |
| Brick pages | `/opt/gm/docs/bricks/<brick-id>.md` | v0.6: configs `<game_id>_bastion_doc-<brick-id>`, each brick's `docs/player.md`, one per brick of a node the players may reach, written by `gmctl fit` (capture W2 item 1); root, `0444` |
| Player home | `/home/player` | volume `home`; `player`, `0751` (v0.6: the front's account passes through to `~/reports/` alone) |
| Reports folder | `/home/player/reports/` | v0.6: `player`, `0755`, made by the entrypoint when missing (a link or a file in its place is replaced); served at `/reports/` |
| Starter marker | `/home/player/.gm-starter-copied` | root, `0444` |
| Inner-hop key | `/home/player/.ssh/id_ed25519` | `player`, `0600`, rewritten at each start |
| `.pgpass` | `/home/player/.pgpass` | `*:*:*:dba:<password>`, then, with `fogbank_admin_password` (0.9.0), `<server>:*:*:admin:<password>` per `managed-db` server; `player`, `0600`, rewritten at each start |
| Secrets | `/opt/gm/secrets/player_ssh_key`, `dba_password`, `tools_password`, and `fogbank_admin_password` in a game with a `managed-db` server | root, `0400` |
| Fogbank initial state | `/opt/gm/fogbank/initial-state.json` | 0.9.0: config, root, `0444`, in a game with Fogbank servers only |
| Fogbank state file | `/run/fogbank/state.json` | 0.9.0: root, `0444`, in `/run/fogbank/` (root, `0755`); the entrypoint's copy of the initial state at each start, then the provider's, written through exec every round, whole, through a temporary file renamed over it (capture W2 §4.1). Holds nothing the players may not see |
| Fogbank console's pages | `/run/web-front/www/console/` | 0.9.0: `index.html`, `types.html`, `events.html`, `budget.html`, `servers/<name>.html`; root:www-data, `0750` folders, `0440` pages, each through a temporary file moved into place, by the s6 service `console` (root, `render-console --loop`) at every change of the state file (polled each second) and every 60 s; a server's page no longer in the state is removed |
| Fogbank's shared code and CLI | `/usr/local/lib/gm/Fogbank.pm`, `/usr/local/lib/gm/render-console`, `/usr/local/bin/fogbank` | 0.9.0: the state's reader and wording (core `JSON::PP`), the renderer (with the forms of a `fixable` server), the CLI's read and write verbs |
| Request wrapper | `/usr/local/sbin/gm-fogbank-request` | 0.9.0: root, `0755`; run through `sudo` by `player` (origin `cli`) and `www-data` (origin `console`), nobody else; the spool's only writer (capture W2 §6.1, §6.2) |
| sudo's rules | `/etc/sudoers.d/gm-player` | 0.9.0: root, `0440`, in the image; log `/run/gm/sudo.log` (root) |
| Request spool | `/var/spool/fogbank`, a link in the image to `/run/spool/fogbank` | 0.9.0: `requests/` and `processing/`, root, `0700`, made at each start in a game with Fogbank servers (on the `run` volume: a request left unclaimed at a restart is lost, spec D702); files root `0600`, claimed by the provider through exec |
| Form handler | `/usr/local/lib/gm/fogbank-form`; socket `/run/fcgiwrap/fcgiwrap.sock` | 0.9.0: root, `0755`, run as `www-data` by fcgiwrap; the socket `0660` `root:www-data` in `/run/fcgiwrap` (`root:www-data`, `0750`, made at each start in a game with Fogbank servers) |
| `/docs/fogbank`'s source | `/usr/local/share/gm/fogbank.md` | 0.9.0: in the image, rendered at start-up in a game with Fogbank servers only |
| Panel's initial state | `/opt/gm/panel/initial-state.json` | 0.10.0: config `<game_id>_<bastion>_panel_state`, root, `0444`, in a game with a `panel:` or a scheduled handout only (v1.2 W2 §12.1, written by `render`, chunk 5); `"panel": true` makes a game with a panel, `false` one with scheduled handouts alone |
| Panel's state file | `/run/panel/state.json` | 0.10.0: root, `0444`, in `/run/panel/` (root, `0755`); the entrypoint's copy of the initial state at each start, then the panel's loop's (W2 §9.1). Holds nothing the players may not see |
| Panel's page and the home | `/run/web-front/www/panel/index.html`; `/run/web-front/www/index.html` from `/run/gm/home.html` | 0.10.0: root:www-data `0440`, by the s6 service `panel` (root, `render-panel --loop`) at every change of the state file and every 60 s: `/panel/` in a game with a panel; the home rewritten from the entrypoint's copy, the handouts delivered announced in place of its marker |
| Panel's shared code and CLI | `/usr/local/lib/gm/Panel.pm`, `/usr/local/lib/gm/render-panel`, `/usr/local/bin/panel` | 0.10.0: the state's reader and wording, the renderer, the CLI (`state`, `history`, `press`) |
| Panel's wrapper and spool | `/usr/local/sbin/gm-panel-press`; `/var/spool/panel`, a link to `/run/spool/panel` | 0.10.0: the wrapper root `0755`, run through `sudo` by `player` (`cli`) and `www-data` (`console`); the spool's `requests/` and `processing/` root `0700`, made at each start in a game with a panel |
| `/docs/panel`'s source; the game's page | `/usr/local/share/gm/panel.md`; seed file `panel.md` (`/home/player/panel.md`) | 0.10.0: the generic page in the image (`docs/panel.md`, control-panel-player.md Part 1); the game's page the scenario maps as `panel.md: player/panel.md` (W2 §12.3), at `/docs/panel-game`; both in a game with a panel only |
| sshd host key | `/var/lib/gm-sshd-keys/ssh_host_ed25519_key` | volume `hostkeys`, root, `0700` dir |
| Password file | `/etc/shadow` | a plain file of the image, root:shadow, `0640`; `player`'s password empty, every other account locked (see below) |
| Runtime | `/run` | volume `run`, emptied at each start |
| Validator | `/opt/gm/validator/validate.sh` | `/usr/local/bin/gm-validate` links to it |
| Entrypoint | `/usr/local/sbin/gm-entrypoint` | |
| Health check | `/usr/local/lib/gm/healthcheck` | |
| SSH client settings | `/etc/ssh/ssh_config.d/gm-game.conf` | see "Inner hop and host keys" |
| Web front directory | `/run/web-front/` | root:www-data, `0750`, rewritten at each start, routes or none; `tmp/` (www-data, `0700`) holds nginx's pid and temporary files |
| Web front configuration | `/run/web-front/nginx.conf` | root, `0444` |

| Web front's own answers | `/run/web-front/www/` | root:www-data, `0750`: `index.html` (the home at `/`, see "Web front" under "Access"), `docs/<id>.html` and `docs/bricks/<brick-id>.html` (the documentation site) and `not-found.txt` (the 404 body), `0440`; `routes/<name>/`, one empty directory per route (and `routes/reports/`), from which nginx answers `/<name>` with the redirect to `/<name>/` |
| Page renderers | `/usr/local/lib/gm/pages.sh`, `/usr/local/lib/gm/html-ids`, `/usr/local/lib/gm/render-status` | v0.6: the page functions (`md_page`: `cmark-gfm -e table`, then `html-ids`), sourced by the entrypoint and `render-status`; `html-ids` gives each heading its GitHub id, points links between starter files to `/docs/` and, with the status map, links each partner's status page under its heading; `render-status` writes the partners' status pages |
| Partners' status file | `/opt/gm/secrets/partners_status.json` | v0.6: secret `<game_id>_partners_status`, kind `rendered`, written by `gmctl render` (and a restart's re-render) into `local/<playground>/secrets/partners_status.json`, mounted only when a third party has a player document; root, `0400`: it holds incidents still to come (capture W2 item 1) |
| Status pages | `/run/web-front/www/status/<id>/index.html` | v0.6: root:www-data, `0750` folders, `0440` pages, rewritten every minute by the s6 service `status-pages` (root), each through a temporary file moved into place |
| Web front service | `/etc/s6-overlay/s6-rc.d/web-front/run` | nginx as `www-data` |

### Start-up (`gm-entrypoint`, every container start)

1. Empties `/run` and recreates `/run/sshd`, `/run/gm` (root, `0700`) and
   `/run/tmp` (`/tmp` and `/var/tmp` link to it). `/run` is the named
   volume `run`, for the reason given in the PostgreSQL brick's
   [GM notes](../../postgres/docs/gm.md#why-run-is-a-volume) (capture
   W1-E). 0.9.0: when the initial state `/opt/gm/fogbank/initial-state.json`
   is mounted, fails the container unless it is a Fogbank state of format
   1, then copies it whole to `/run/fogbank/state.json` (root, `0444`,
   through a temporary file renamed into place) before s6 starts the
   console's renderer (capture W2 §4.1, spec D699).
2. Creates the ed25519 sshd host key in the `hostkeys` volume if it is not
   there yet.
3. Fails the container if a secret is missing or empty, if
   `dba_password` or `tools_password` is not a single line, or if
   `player_ssh_key` does not load as an unencrypted private key. When
   the scenario maps `partners.md`, writes `/run/gm/starter/partners.md`,
   each `{{credential:<name>}}` replaced by the secret
   `/opt/gm/secrets/http_<name>`, failing the container on a name that is
   not a credential's or has no secret (v0.5, spec D365, D433). 0.9.0:
   with `fogbank_admin_password` mounted, reads the `managed-db` servers'
   names from the initial state, failing the container on a name that is
   not a server's.
4. None since 0.8.0 (its number kept): `player`'s password is empty in
   the image, and nothing about it is written at start-up. Until 0.7.0
   this step wrote the per-game password's hash into `/run/gm/shadow`.
5. Fails the container if a required starter pack file (`README.md`,
   `story.md`, `issues.md`) is missing. If `~/.gm-starter-copied` is
   absent, copies the starter pack into `/home/player` (`player`,
   `0644`; `partners.md` from its resolved copy), skipping any file
   already there and an optional file (`data-policy.md`, `partners.md`,
   `data-register.md`) the scenario provides none of, then writes the
   marker.
6. Writes `~/.ssh/id_ed25519` (final newline added back; OpenSSH refuses a
   key without it) and `~/.pgpass` (`:` and `\` escaped; 0.9.0, one
   `admin` line per `managed-db` server after `dba`'s). Whatever the
   player left at those paths is removed first, so a symlink cannot point
   root's write elsewhere.
7. Reads `GM_WEB_ROUTES`, failing the container on a token that is not
   `name=node:port` or, cold storage's console, `name=host:port:console`
   (lowercase names, as the loader checks them) or on a
   route given twice. Then, routes or none (D224), with no login (0.8.0):
   writes `/run/web-front/www/` (the front's own answers, served as
   static files: the pages, rendered from `/opt/gm/starter/`, the home
   opening on its Access section, which shows the `dba` password and,
   when a route is named `grafana`, Grafana's login with the tools
   password; and the 404 body) and `/run/web-front/nginx.conf` (the page
   at `/`, one `location /<name>/` per route, see "Web front" under
   "Access"; 0.9.0, with the initial state, `location /console/`,
   `/docs/fogbank`, the Sites entry and, with the master user's secret,
   its Access row); fails the container if `cmark-gfm` cannot render a starter
   file or nginx (`nginx -t`, as `www-data`) refuses the configuration.
8. Execs s6-overlay's `/init`, which supervises `sshd` and `web-front`
   (and `status-pages` and, 0.9.0, `console`, each down by design without
   its input).
   The `web-front` service, keyed on `/run/web-front/nginx.conf`, finds it
   at every start; without it (a start that wrote none) it would mark
   itself once-only (`s6-svc -O`) and exit.

Seeded once: the starter pack (on a fresh `home` volume) and the sshd host
key (on a fresh `hostkeys` volume). Rewritten at each start: `/run` (the
Fogbank state file included: the provider rewrites it on its next loop),
`~/.ssh/id_ed25519`, `~/.pgpass`, and the web front's configuration and
pages.

### Why `player`'s password is empty

The owner's ruling of 2026-11-23, after the junior week's first game:
the bastion's access asks for no password, on SSH or on the web front;
the credentials the players' tools need are on the home's Access
section. The ruling is about the bastion's access only: the nodes still
take the key, PostgreSQL the `dba` password, Grafana its own login.

How SSH logs `player` in without a prompt: the image empties `player`'s
password (`passwd -d player`, so `player::` in `/etc/shadow`, a plain
file of the image, root:shadow, `0640`). sshd runs without PAM (`UsePAM
no`, as on the database node) and reads `/etc/shadow` itself; with
`PasswordAuthentication yes` and `PermitEmptyPasswords yes`, OpenSSH
accepts the client's first attempt, the `none` method, for an account
whose password is empty, so the client never asks for one. Nothing is
written at start-up, and the root filesystem stays read-only. `passwd`
cannot set a password: `/etc/shadow` is read-only.

What still holds: `AllowUsers player` (no other account logs in, and
every other account's password stays locked), `PermitRootLogin no`, no
public key (`PubkeyAuthentication no`, `AuthorizedKeysFile none`), no
keyboard-interactive, no forwarding of any kind, the read-only root
filesystem, and `sudo` for Fogbank's request wrapper alone (0.9.0).

## Connections

The bastion provides two interfaces and consumes four, of three kinds
(`interfaces` in `brick.yaml`): `ssh` on port 22, `sql` on port 5432, and
`ui` twice, on ports 9090 and 3000.

- **Provides `ssh`, SSH protocol, port 22**: the players, from outside
  the game. The scenario's `published_ports: [{port: 22, default: 2222}]`
  (`extra.published_port_default: 2222`) publishes it on the host that
  runs the bastion, and the local implementation records the port
  actually used. The players log in as `player` with no password (see
  "Access"). The game assistant reaches it the same way, `ssh -p <port>
  player@<address> '<read>'`; its shared socket (`ssh -M -S
  ~/.ssh/dbagm-<game>.sock -fN -p <port> player@<address>`) remains
  possible but optional.
- **Provides `web-front`, HTTP, port 8080**, in every game (D224): the
  players' browsers, from outside the game. The scenario publishes
  `{port: 8080, default: 8080}` (`extra.web_front_port_default: 8080`)
  beside SSH's, in host mode like it; these two are the only ports a game
  publishes. Without routes it serves the starter-pack page alone.
- **Consumes `ssh`, SSH protocol, port 22**, on the in-game nodes, by node
  name: the inner hop, `ssh <node>` as `player`, with the key
  `~/.ssh/id_ed25519` written from the secret `player_ssh_key`. The other
  side is every node whose brick provides `ssh` (in v0.2, every node but
  the bastion: `postgres`, `prometheus`, `postgres-exporter` and
  `grafana` all provide it), which must carry the matching public key
  (`player_ssh_pubkey`) and share a network with the bastion. `gmctl deploy` generates the pair;
  no brick parameter supplies it.
- **Consumes `sql`, PostgreSQL protocol, port 5432**, on the database
  nodes, by node name: `psql -h <node>` as the role `dba`, with the
  password from `~/.pgpass`, written from the secret `dba_password` (the
  same secret as the database node's, generated by `gmctl deploy`). sshd
  sets `PGUSER=dba` and `PGDATABASE=postgres` for SSH sessions, so `psql
  -h <node>` needs no other option. Before the wiring works: the database
  node's seed files listen on port 5432 and let `dba` in from the game's
  network (PostgreSQL brick, [GM notes](../../postgres/docs/gm.md#what-the-seed-files-must-contain)).

- **Consumes `ui`, HTTP, ports 9090 and 3000**, on the nodes the routes
  name, by node name: the topology's web interfaces (`prometheus` on
  port 9090, `grafana` on port 3000), each declaring `web_path:
  /<route>/` and serving under that path itself. The front resolves the node name through Docker's DNS at
  request time, so an upstream that is down answers 502 until it is back,
  and never stops the front or the bastion.

**Monitoring**: `brick.yaml` declares no monitoring exposure, and the
bastion has no metrics endpoint. The sshd log and the web front's errors
(an unreachable upstream) go to the container's output only (`gmctl
logs`); the front keeps no access log.

**Mounted material**: the image accepts another brick's mounted companion
material (`brick.yaml` `receives`): it runs s6-overlay `3.2.3.2`, and the
commands `sh`, `cat`, `du`, `df`, `awk`, `sed`, `grep`, `sleep`, `perl`,
`s6-svstat` and `s6-setuidgid` are on an s6 service's PATH. A brick whose
mounted material requires no more than that (such as `prometheus`'s
node-health script) can be mounted into this node; the cost of that
material is stated by the brick that ships it, not here.

### Inner hop and host keys

Capture W1-E. The database node's sshd host key is created anew whenever
its container is replaced. A remembered key would then make `ssh db`
refuse to connect ("REMOTE HOST IDENTIFICATION HAS CHANGED") until the
player removes the entry, which is a dead end for a student.

**Chosen approach: no strict checking, for in-game node names only.**
`/etc/ssh/ssh_config.d/gm-game.conf` (root-owned, read-only) applies to
host names without a dot (`Host * !*.*`): `StrictHostKeyChecking no`,
`UserKnownHostsFile /dev/null`, `LogLevel ERROR`. Nothing is remembered,
so a node replacement never locks the player out, and no "permanently
added" warning shows. Peers are reached by node name only (master spec
7), and node names have no dot. Addresses and domain names keep OpenSSH's
default checks.

The same block sets `ServerAliveInterval 60`: the inner hop goes through
the node's Swarm service address (IPVS), which forgets a TCP flow idle
for about 900 s, so an `ssh <node>` session left idle longer would hang.

The alternative, `accept-new` with a known_hosts the entrypoint resets,
was not taken: it only resets when the *bastion* restarts, so a database
node replaced mid-game would still lock the players out.

What it costs: no protection against a man-in-the-middle on the game's own
overlay network, which only the game's containers are on. A player may
override it in `~/.ssh/config`; nothing in the game depends on it.

## Access

### SSH server

- Login as `player` only (`AllowUsers player`), with no password and no
  key (0.8.0, the owner's ruling of 2026-11-23): `player`'s password is
  empty and `PermitEmptyPasswords yes` lets OpenSSH's `none` method in
  (see "Why `player`'s password is empty"). Public keys,
  keyboard-interactive and root are refused.
- `PerSourcePenalties no`: players often share one source address (a
  classroom NAT, or Swarm's routing mesh), and OpenSSH's default
  per-source penalties would lock all of them out.
- No forwarding of any kind (TCP, agent, X11, tunnels): players work on
  the bastion, and the database node's ports stay inside the game's
  network. `sftp` and `scp` are allowed, so players can copy
  `~/report.md` or notes to and from their machines.
- `SetEnv PGUSER=dba PGDATABASE=postgres` for SSH sessions, so
  `psql -h <node>` needs no other option.
- The host key survives a container replacement (volume `hostkeys`), so
  the players' own SSH clients do not see it change.

### Account, paths and write policy

- `player`, group `player` alone, never in `sudo` nor `www-data`. Since
  0.9.0 (v1.1 master spec 8.5; spec D684) `sudo` runs one command as
  root, with no password, for `player` and for `www-data`:
  `/usr/local/sbin/gm-fogbank-request`, Fogbank's request wrapper
  (`sudo_wrappers`), with any arguments, which the wrapper checks itself.
  `/etc/sudoers.d/gm-player` (`root:root` `0440`, in the image) holds
  those two `NOPASSWD` lines and the PostgreSQL brick's `Defaults`
  (`env_reset`, `secure_path`, `!syslog`, `logfile=/run/gm/sudo.log`,
  `lecture=never`, `!mail_badpass`), nothing else: no `ALL` command, no
  other tag. `player`'s password is empty and Debian's PAM `nullok`
  accepts it, so membership of `sudo` would open everything: the group
  has no member. The players run the validator as `gm-validate`.
- Writable: `/home/player` (`~/report.md`, notes; `~/.ssh/id_ed25519`
  and `~/.pgpass` are rewritten at each start), and the scratch space
  `/tmp` and `/var/tmp`, both links to `/run/tmp` (root, `1777`, emptied
  at each start, see "Start-up").
- Protected (root-owned, read-only): `/etc/ssh/sshd_config`,
  `/etc/ssh/ssh_config.d/gm-game.conf`, the entrypoint, the health check,
  the validator, and the s6-overlay
  service definitions (`/etc/s6-overlay/s6-rc.d`,
  `/etc/s6-overlay/user-bundles.d`).
- Write policy: `report-only`. Nothing on the bastion is part of the game:
  players write only their home and the scratch space.
- The web front's files under `/run/web-front/` are root-owned, and
  `player` cannot write them.

### Web front

Master spec 7.6; access model 5 ("Bastion and web front"), 6 and 7.

- **Where**: `http://<host>:<port>/`, the home, and
  `http://<host>:<port>/<route>/`, `<port>` being the port the local
  implementation recorded for container port 8080 (default 8080),
  `<route>` a key of `web_routes`. With the v0.2 monitoring bricks:
  `/prometheus/` and `/grafana/`. `/<route>` redirects to `/<route>/`.
  The front's own (v0.6, master spec 7.1 to 7.5; capture W2 item 2):
  `/docs/<id>`, `/docs/bricks/<brick-id>`, `/reports/` (and, with
  partners, `/status/<id>/`; 0.9.0, with Fogbank servers, `/console/`);
  a route named `docs`, `reports` or `status` is refused (by the loader,
  and by the entrypoint; `console` too, by the entrypoint). Any other
  path answers 404.
- **The home** (`/`, v0.6 master spec 7.2): one HTML page (`text/html`,
  UTF-8), a header naming the customer (the first `# ` heading of the
  handed-over `story.md`), then **Access** (0.8.0, the owner's ruling of
  2026-11-23; `<section id="access">`, first): a table What / How /
  Credentials with every credential the players' tools need, in this
  order: the bastion (`ssh -p <port> player@<address>`, user `player`,
  no password and no key), this web site (no login), the nodes (`ssh
  <node>` from the bastion, the key in `~/.ssh/id_ed25519`), PostgreSQL
  (`psql -h <node>` from the bastion, role `dba`, its password, which
  `psql` reads from `~/.pgpass` by itself), one row per route (`grafana`:
  its own login, user `admin`, the tools password, with "do not change
  its users or this password"; any other route: "No login"), and, when
  `partners.md` is present, a row pointing to `/docs/partners` and
  `~/partners.md`, where each partner credential is; 0.9.0, with
  `fogbank_admin_password` mounted, "The managed databases (Fogbank)"
  before it: `psql -h <server> -U admin -d <database>` per `managed-db`
  server, role `admin`, its password. Then two lists: **Sites** (`<section
  id="sites">`: 0.9.0, "Fogbank console", `/console/`, first when the
  state file exists; one link `/<route>/` per route of `GM_WEB_ROUTES`, then
  **Reports**, `/reports/`, always) and **Documents** (`<section
  id="documents">`: one link `/docs/<id>` per starter file present, in
  this order: `readme`, `story`, `issues`, `data-policy`, `partners`,
  `data-register`, `network-overview`, `mapping-v1` (0.10.0, "Mapping
  v1", a schema mission's mapping; its `.sql` handouts have no page);
  then **Tools**, one link
  `/docs/bricks/<brick-id>` per brick page delivered, by its first
  heading, by brick id, and, 0.9.0 with Fogbank servers, `/docs/fogbank`
  last). An absent element leaves nothing: no link, no page, no Access
  row.
- **The Fogbank console** (`/console/`, 0.9.0; v1.1 master spec 8.1,
  8.2, 9.4): Servers (`/console/`), a server (`/console/servers/<name>`),
  Types and prices (`/console/types`), Events (`/console/events`, every
  request, outcome and status event, newest first) and Budget
  (`/console/budget`, its by-server table sortable by an inline script,
  the front's only one), rendered by the s6 service `console` from
  `/run/fogbank/state.json`, never from anything the players may not see.
  No login. nginx: `location /console/`, `try_files $uri.html
  ${uri}index.html =404`; `/console` redirects to `/console/`; any other
  path under it 404, but `/console/request`. Without the initial state (a game without Fogbank servers)
  `console` asks s6 not to restart it, and neither `/console/`,
  `/docs/fogbank` nor the Sites entry exists.
- **The console's forms** (0.9.0; master spec 8.3; spec D683, D713): a
  `fixable` server's page carries a Requests section (resize to another
  type of the ladder, reboot and, on `managed-db`, set a parameter,
  enable an extension, download a listed log file). Each posts its kind
  (`fogbank`), verb and arguments to `/console/request`, nginx's `location
  = /console/request` (GET and POST alone, 4 KiB at most, no request
  header passed, `HTTP_PROXY` empty, `SCRIPT_FILENAME` fixed to the
  handler), on fcgiwrap's unix socket. The handler,
  `/usr/local/lib/gm/fogbank-form` (Perl, as `www-data`), refuses a kind
  it does not map to a wrapper before any wrapper runs, checks the
  syntax (W2 §6.1: the kind's verbs, names `[a-z0-9._-]{1,63}`, a value of
  1 to 256 printable characters, no other field), then submits through
  `sudo -n /usr/local/sbin/gm-fogbank-request`, a list exec with a clean
  environment; it never writes the spool. A 303 leads to the request's
  page, `/console/request?kind=fogbank&id=<id>`, "submitted" (refreshed
  every 3 s) until the state file holds its outcome event. A refusal is a
  400 page with the reason. The s6 service `fcgiwrap` runs `spawn-fcgi -n
  -s /run/fcgiwrap/fcgiwrap.sock -M 0660 -G www-data --
  /command/s6-setuidgid www-data /usr/sbin/fcgiwrap` as root: spawn-fcgi
  makes the socket (`0660` `root:www-data`, in `/run/fcgiwrap`,
  `root:www-data` `0750`) and execs s6-setuidgid, which execs fcgiwrap as
  `www-data` (spawn-fcgi's `-U` refuses root as the socket's owner, and
  its `-u` gives the socket to that user). No process of the path runs as
  root but the wrapper, and nothing listens on TCP.
- **The request limits** (0.9.0, a game option, off by default; master
  spec 8.7, interfaces §13.2): for a game whose bastion is reachable
  beyond a trusted network. With `GM_REQUEST_LIMITS=on` the entrypoint
  writes `/run/fogbank/request-limits`, which the wrapper and the form
  handler read (never the environment, which sudo and fcgiwrap do not
  pass), and:
  - the wrapper takes an exclusive `flock` on `requests/`, counts the
    `<id>.json` files in `requests/` and `processing/`, and at 16 refuses
    with "too many requests waiting (16); submit again once some are
    done", exit 3, nothing written (its exits: 0 submitted, 1 broken, 2
    malformed, 3 over the limit); `fogbank` prints that text and exits 2,
    the form handler answers 429 with it;
  - the form handler first refuses a `POST` with 403, "this form must be
    sent from the Fogbank console", when `Sec-Fetch-Site` is present and
    not `same-origin`, or `Origin` is present and its host and port are
    not the request's `Host` (`Origin: null` included); nginx passes
    these three headers, each only when present, in this mode alone;
  - nginx limits `POST /console/request` per client address, 12 a minute
    with a burst of 6 (`limit_req`, an empty key for any other method, so
    the request's page is never limited), answering 429 with the internal
    page `/console/too-many-requests.html`, "Too many requests: wait a
    minute, then submit again.", written at start. Behind Swarm's ingress
    every client may share one address: in practice the whole front's
    limit, accepted as defence in depth.

  The provider's own limit (3 changes waiting per server) is on the GM
  side. Off, none of this exists and the bastion is as before.
  Without the initial state the service stays down.
- **The `fogbank` CLI** (0.9.0; master spec 8.4, 7.6): as `player`,
  `fogbank servers`, `show <server>`, `types`, `events [<server>]`,
  `budget`, `params <server>`, `logs <server>`, each printing its
  console page as text from the state file; exit 1 when the state cannot
  be read or names no such server, 2 on a usage error. Its write verbs
  (`resize <server> <type>`, `reboot <server>`, `set-param <server>
  <setting> <value>`, `enable-extension <server> <extension>
  [<database>]`, `logs <server> --download <file>`) submit through `sudo
  -n /usr/local/sbin/gm-fogbank-request` (`download-log` for the last),
  print `submitted: request <id>`, then wait up to 60 s for its outcome
  event in the state file and print it as `<outcome>: <message>`: exit 0
  when `done`; 1 when `refused`, `failed` or no outcome in time; 2 when
  the wrapper refuses the request as malformed, its reason printed. The
  game assistant reads the console through it, and runs no write verb.
- **The request wrapper** `gm-fogbank-request` (0.9.0; master spec 8.5;
  capture W2 §6.1, §6.2; spec D707): `<verb> <argument>...`, the players'
  verbs only (`resize`, `reboot`, `set-param`, `enable-extension`,
  `download-log`; any other, `params` included, is `<verb> is not a verb
  of fogbank`), names `[a-z0-9._-]{1,63}`, a value of 1 to 256 printable
  UTF-8 characters, the origin from `SUDO_USER` (`player`: `cli`,
  `www-data`: `console`, anyone else refused). A malformed request: its
  reason on stderr, exit 2, nothing written. A well-formed one: one file,
  W2 §6.1's keys in order, its kind `fogbank`, written as
  `requests/.<id>.tmp` then renamed `requests/<id>.json`, its id printed.
  No spool (a game without Fogbank servers): exit 1. On a VPS-hosted game
  the open front makes the form an internet-reachable path to it: its
  checks are the boundary.
- **The control panel** (0.10.0; v1.2 master spec 6.6, 6.8; access model
  7; W2 §8.3 to §9, §12.3). A game with a panel is one whose initial state
  `/opt/gm/panel/initial-state.json` says `"panel": true`; without it,
  nothing of the panel shows: no Sites entry, `/panel/` and
  `/panel/request` 404, `panel` prints "this game has no panel" (exit 1),
  the wrapper refuses the same (exit 2). In a game with one:
  - **The page** `/panel/`, written by the s6 service `panel` from the
    state file: the state and since when, then one card per team (its
    running action with its text, start time and a spinner; each button
    with its label and description, greyed with "Not available: <reason>"
    when the state says so, a confirmation opened once before the form
    when it has one, a choice from its list), then the history, newest
    first, then "As of <now>". It reloads every 15 s while an action
    runs. Listed under Sites as "Control panel"; its nav links
    `/docs/panel` and `/docs/panel-game`.
  - **A press** goes from the page's form to `/panel/request` (the same
    handler `fogbank-form` and socket as `/console/request`, its kind
    `panel` alone: each location refuses another kind, 400), or from
    `panel press <button> [<choice>]`, through `sudo -n
    /usr/local/sbin/gm-panel-press`: the button one of the initial
    state's, a choice given exactly when the button has one and one of
    its values (the request carries `{<choice name>: <value>}`), the
    origin from `SUDO_USER`; refusals exit 2 with W2 §9.3's texts, before
    the spool. The page and the CLI then wait for the press's `history`
    entry and show its text; the request's page keeps refreshing while
    the entry is `running`.
  - **The request limits** (`GM_REQUEST_LIMITS=on`, W2 §8.5): the
    entrypoint writes `request-limits` into `/run/fogbank/` with Fogbank
    servers and into `/run/panel/` with a panel, and stops the start with
    neither; the wrapper's pending limit (16, "too many presses waiting
    (16); press again once some are done", exit 3), nginx's zone
    `panel_request` (12 a minute, burst 6, 429 to
    `/panel/too-many-requests.html`), and the origin check ("this form
    must be sent from the control panel", 403).
  - **Documentation**: `/docs/panel` (the generic page) and, with the
    seed file, `/docs/panel-game` (the game's page, generated by the
    `control-panel` skill), both under Tools after the brick pages.
  - **Scheduled handouts** (a state with a `handouts` entry, a panel or
    not): the s6 service `panel` announces each on the home, newest
    first, in a section "Announcements" at its top.
  - `panel` is refused as a route name in `GM_WEB_ROUTES`.
- **Style** (0.8.0): every page the front writes carries a small inline
  stylesheet (light and dark through `prefers-color-scheme`, a maximum
  width of 58rem, sections as cards, styled tables and code); no
  external resource, games run offline.
- **The documentation site** (`/docs/`, master spec 7.3): each page
  rendered at each start from the starter pack as handed over (the
  mounted `/opt/gm/starter/`, `partners.md` with its credentials written
  in, never the players' home copies) and from the brick pages
  (`/opt/gm/docs/bricks/`), by `cmark-gfm -e table` (GitHub tables; raw
  HTML replaced by a `raw HTML omitted` comment, `cmark-gfm`'s safe
  default, never `--unsafe`), then `html-ids`: every heading gets an id
  by GitHub's rule (so `partners.md#<anchor>` resolves), and a link to
  a starter file (`partners.md#x`) points to its page (`/docs/partners#x`).
  Each page links home. nginx: `location /docs/`, `try_files $uri.html
  =404`.
- **The partners' status pages** (`/status/<id>/`, master spec 7.6;
  capture W2 items 1 and 2): one per third party with a player document,
  written every minute by the s6 service `status-pages` (root, running
  `render-status`, then sleeping 60 s) from the status file, which only
  root reads: the partner's name, "Operational" or "Incident ongoing"
  (an admitted incident started and not ended), each admitted incident
  whose start has passed, newest first, its title, text, start and, once
  passed, end, in UTC; an incident not yet started is absent. Linked from
  the home's Sites by the partner's name and from the partner's section
  of `/docs/partners` ("Status page", under the heading whose id is the
  `player_doc`'s anchor). Without the status file `status-pages` asks s6
  not to restart it (down, as `web-front` without its configuration) and
  no `/status/` page exists. A live page, not a handout: the
  static-snapshot rule does not apply. Never a route to a third party's
  node. In a fake game the instants fall where the virtual timeline puts
  them (`render.t0_instant` reads `timeline.virtual_t0`, chunk 9).
- **Reports** (`/reports/`, master spec 7.5): `~/reports/` served
  read-only (GET and HEAD) as nginx's directory listing, with
  `Content-Security-Policy: sandbox allow-scripts` on every answer, the
  files' types from `/etc/nginx/mime.types`; `disable_symlinks on`, so a
  link a player makes there is never followed; anything outside the
  folder, a missing file or another method: 404. The front never reaches
  into a database node: the players bring a report in one hop, `scp
  <node>:pgbadger.html ~/reports/`.
- **Authentication**: none since 0.8.0 (the owner's ruling of
  2026-11-23): every path answers with no credentials, `/` included,
  and the front never sends a challenge. The upstreams keep their own
  login (Grafana's, user `admin`). Plain HTTP (access model, "Known
  gaps").
- **Cold storage's console** (v0.5): `GET /cold-storage/` and `GET
  /cold-storage/manifests` only, forwarded to `/` and `/manifests` with
  `Host: cold-storage` and the query kept; any other path or method under
  it 404 (see "The routes parameter `web_routes`").
- **What it forwards**: the request's method, path and query unchanged;
  `Host` as the browser sent it (`<host>:<port>`, which Grafana compares
  with `Origin`); `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto:
  http`; WebSocket upgrades (Grafana Live). It removes the `Authorization`
  header, so no browser's basic credentials reach an upstream (Grafana
  takes its own login, a form and a cookie), and hides an upstream's
  `WWW-Authenticate` header: its basic-authentication challenge is not
  passed on, since the browser's answer to it would be stripped anyway.
- **Errors**: an upstream that is down or not yet started answers `502`;
  the other routes keep working.
- **Without routes** (no web interface in the topology): the front runs
  all the same, on the published port 8080, with no login, and serves
  its own pages alone, with no route on the home and no Grafana row on
  Access; `tools_password` is still generated and mounted in every game
  (D224; v0.3's D103 no longer holds).
- **Process**: nginx (master and one worker) as `www-data` under s6
  (`web-front`); 256 connections at most; request bodies up to 16M
  (Grafana dashboard imports).

### Capabilities

`cap_drop: ALL`, then the list in `brick.yaml`, checked by dropping each
one in turn (Docker 29.8.2): without `CHOWN`, `DAC_OVERRIDE` or `FOWNER`
the entrypoint fails; without `SETGID`, `SETUID` or `SYS_CHROOT` logins
fail; without `KILL` a container stop with a player logged in
waits out Docker's grace period and ends in `SIGKILL` (exit 137).
`NET_BIND_SERVICE` is not needed under Docker, which sets
`net.ipv4.ip_unprivileged_port_start=0`, but sshd binds port 22, so it
stays for other platforms. `AUDIT_WRITE` is needed (added in 0.8.0;
confirmed live on 2026-11-23): sshd writes a Linux audit record for a
terminal (PTY) session, even without PAM, and without
`CAP_AUDIT_WRITE` an interactive login is cut right after it opens. A
command without a terminal (`ssh player@<address> <command>`) works
without it. The web front needs none of its own: it listens on an
unprivileged port, and `s6-setuidgid www-data` uses `SETUID` and
`SETGID`, already in the list. 0.9.0: `sudo` is setuid root and needs
`SETUID`, `SETGID` and `AUDIT_WRITE` (its audit record of each command),
and `spawn-fcgi` `SETUID` and `SETGID` to become `www-data`; for the same
reason `no-new-privileges` stays off on the bastion.

### What the GM uses

`gmctl exec --node <bastion> --user player` (or `--user root`): the
official validator run, and fetching the players' `~/report.md`
(`printf '%s\n' 'cat ~/report.md' | tools/gmctl exec <dir> --playground
<pg> --node <bastion> --user player`). `gmctl logs --node <bastion>`
shows the sshd log.

## Footprint

Default footprint in `brick.yaml`, in the shape of a scenario node's
`resources`: limits CPU `0.5` and memory `256M`; reservations CPU `0.25`,
memory `128M` and disk `256M` (v0.1's single figures became the
reservations, the limits twice the CPU and memory). No allowed range. It
excludes any material other bricks mount into the node: what that adds
per node is stated by the brick that ships it, and the GM adds it to the
node's `resources` in the scenario. The scenario sets the node's own
`resources` (limits for CPU and memory, reservations for CPU, memory and
disk), and `gmctl` uses those, never the brick's footprint. The renderer
applies the CPU and memory limits and reservations; disk is only counted
by the capacity check (`gmctl fit`: reservations plus 10 % headroom
against the playground); the volumes themselves have no size limit.
Disk growth per hour (`disk_growth_per_hour`): `1M`, for the players'
notes and reports; the v0.3 rehearsal, with no player, measured none
(below).

What makes it grow: the number of players logged in at once (an sshd
process, a shell and a `psql` or `ssh` client each), and what they keep
or copy into their home (`scp`, `sftp`, query output saved to files). The
starter pack, the key and `.pgpass` are a few kilobytes. Size the memory
limit from the expected number of simultaneous sessions, and the disk
reservation from what the players may save. The levers that shrink it:
fewer simultaneous sessions (players sharing a session), and a smaller
limit for a single-player game.

The web front fits within these figures, which v0.2 leaves unchanged:
measured in the stack test (Docker 29.9.1, idle, 2026-10-21), the
bastion's container uses about 5 MiB of memory with the front and 2.8 MiB
without; nginx's master and worker show about 13 MiB resident, most of it
shared libraries. What makes the front grow: the players' browsers
(Grafana dashboards issue several requests per panel and refresh), each
proxied response buffered in memory or, above nginx's buffers, under
`/run/web-front/tmp/` (the `run` volume). CPU: until 0.7.0, a password
check (SHA-512 crypt) per request, a few milliseconds each; none since
0.8.0, the front having no login.

At rest since v0.4, the front running in every game: measured in the
stack test (armenelos, Docker 29.9.1, idle, 2026-10-30), the bastion's
container uses 5.1 MiB of memory with routes and 4.9 MiB without, serving
the page alone, where v0.3's bastion without routes, with no nginx, used
2.8 MiB; nginx's master and worker show 12.8 MiB resident with routes and
12.1 MiB without. The page is a few kilobytes under `/run/web-front/www/`
(the `run` volume). `cmark-gfm` runs only at start-up, a few milliseconds
per starter file, and holds nothing after; with its two libraries it adds
about 860 KiB to the image (`dpkg`'s installed sizes: 370, 380 and 108
KiB). The figures in `brick.yaml` are unchanged.

At rest in v0.6 (chunk 6: the home, the documentation site, the reports
folder, `jq` and `tmux`): measured in the stack test (armenelos, Docker
29.9.3, idle, 2026-11-17), the bastion's container uses 5.5 MiB of memory
with routes and 5.0 MiB without; nginx's master and worker show 13.2 MiB
resident with routes and 12.3 MiB without: as v0.4 and v0.5. The pages
are rendered once at start-up and hold nothing after: a few kilobytes
each under `/run/web-front/www/` (the `run` volume), one per starter file
and brick page. `jq` and `tmux` run only when a player starts them; with
their four libraries they add 3.6 MiB to the image (`dpkg`'s installed
sizes: `jq` 125, `libjq1` 439, `libonig5` 677, `tmux` 1209,
`libevent-core-2.1-7t64` 306, `libjemalloc2` 876 KiB; the image 199 MB,
from 195). What grows: `~/reports/`, the reports the players bring there
(a pgBadger report is a few megabytes, pgCluu's folder a few more), on
the `home` volume; covered by `disk_growth_per_hour`. The figures in
`brick.yaml` are unchanged.

These v0.6 figures come from the stack test, which runs without a status
file, so with `status-pages` down. With it up: measured in the v0.6
release gate (item 4; armenelos, Docker 29.10.0, 2026-11-20) on
`fixture-clinic-front` deployed alone (the bastion, no routes, the
clinic's nine partners' status pages), read after 150 s at rest
(`status-pages` restarted twice by then): `docker stats --no-stream`
three times 20 s apart, `ps` inside the container. The bastion's
container uses 5.2 MiB of memory (5.20 to 5.21 MiB, CPU 0.00 %, 13
PIDs), against 5.0 MiB with the service down; nginx's master and worker
show 11.2 MiB resident (8872 and 2552 KiB); the status service adds its
`s6-supervise`, 80 KiB, and the `sleep 60` it waits in between renders,
1.7 MiB resident, most of it the C library's shared pages.
`render-status` (`sh` and `jq`, one page per partner) runs a moment each
minute and holds nothing after. The cgroup's `memory.peak`, start-up
included, read 21 MiB. The status pages take 76 KiB under
`/run/web-front/www/status/` for nine partners (280 KiB for the whole of
`/run/web-front/www/`). The figures in `brick.yaml` are unchanged.

Measured in the v0.2 game (`fernway-clinics-monitoring` on the `laptop`
playground, declared at 2 CPU / 4G / 8G on armenelos: AMD Ryzen 5 PRO
8640HS, 11.3 GiB, Docker 29.9.1; 2026-10-21; `docker stats`, the highest
of its samples, the node-health script included), with that scenario's
own `resources` (limits 0.5 CPU / 256M, reservation 96M): at rest 11 to
15 minutes after the deployment 10M and 0.06 CPU; during dashboard loads
(three browsers at a time through the web front, both dashboards, every
panel's query, about 500 requests in 14 s) 18M and 0.20 CPU; during a
pgBadger run on `db` 11M; at rest again after them 18M. Never OOM-killed
nor restarted, never at its limit (`memory.peak`, page cache included,
22M). Its volumes: about 40K.

Measured in the v0.3 rehearsal (`tools/tests/rehearsal.sh`:
`tarnbeck-outdoor-shop` on armenelos, AMD Ryzen 5 PRO 8640HS, 11.3 GiB,
Debian 13, Docker 29.9.1, plus the VPS `vps-5718ad52`, 4 vCPU Intel
Haswell, 7.6 GiB, Docker 29.9.2; 2026-10-28; 46 minutes of load from T0
12:59Z to the hand-over check, the customer's noon peak from 13:00Z;
`docker stats` every 20 s, the node-health script included), with
`tarnbeck-outdoor-shop`'s `resources` (limits 0.5 CPU / 256M, reservation
96M), no player logged in: 11M at most, 0.03 CPU at most; its volumes did
not grow.

### Snapshot

How each volume is copied at hand-over (`snapshot:` in `brick.yaml`):

- `home`, `hostkeys`: `copy`, a tar of the volume while the node runs.
- `run` (`/run`) is never copied.

## Supported faults

Which faults the brick hosts is stated only by each fault's `applies_to`
(D59): a fault instance is accepted on a node when the fault's
`applies_to` names the node's brick and version (`tools/gm/model.py`).
This list is every catalog fault (`faults/`) whose `applies_to` names
`bastion` `0.11.1`, and no other.

Nothing on the bastion is part of the game (master spec 9.2), its write
policy is `report-only`, and a fault in its configuration would cut the
players off from the system they audit: none is written. It hosts two
kinds of handout fault. From v0.5, a **register fault** (master spec 6.4, 13.4): a
change to the starter pack's data register, the optional seed file
`data-register.md`, planted in the handout only. The `data-register`
skill writes the scenario's `player/data-register.md` with the change
applied and the answer key's `register_diff:`; the bastion copies and
shows it as any seed file, and nothing else on it, or in the system,
changes. Its fault id is `governance-register-*` (family `security`),
its resolution *propose*, judged at the final answer against
`register_diff:`; its sealed check reads only that the change is present
in the served handout. From v0.6, a **network-overview fault** (master
spec 6.3, 8.5): a change to the starter pack's network overview, the
optional seed file `network-overview.md`, planted in the handout only on
the same model. The `network-overview` skill writes the scenario's
`player/network-overview.md` with the change applied and the answer key's
`overview_diff:`; the header and **Your access** never change. Its fault
id is `docs-overview-*` (family `documentation`), its resolution
*propose*, judged at the final answer against `overview_diff:`; its sealed
check reads only that the change is present in the served handout.

| Fault | Kind | What it needs from the brick |
|---|---|---|
| `docs-overview-backup-claimed` | seed file (`network-overview.md`) | the optional seed file `network-overview.md` mapped to `player/network-overview.md` (a scenario with a network overview), copied into `/home/player` and served at `/docs/network-overview`; parameters `node` (a customer node with an entry) and `claimed` (the Backups line it claims, trap N5); the sealed check reads `/home/player/network-overview.md` as root with `awk` |
| `governance-register-flow-undeclared` | seed file (`data-register.md`) | the optional seed file `data-register.md` mapped to the scenario's `governance.register` (a scenario with a data register), copied into `/home/player` and shown on the page's "Data register" section; parameter `recipient` (default `Cold Storage`), the processor the handout names nowhere (dropped from every entry's recipients and, for cold storage, its copies); the sealed check reads `/home/player/data-register.md` as root with `awk` |

Faults it lends itself to with no definition yet: the other register
traps (an entry out of date, a column or a store missing, a wrong class,
a wrong retention, the register absent, the register vague; the
`data-register` skill's table), each a change to `data-register.md`; the
other overview traps (master spec 8.5's N1 to N4 and N6 to N10: a node
missing or invented, a stale version, a wrong sizing, a background task,
a user or a third party wrong or missing, the page vague), each a change
to `network-overview.md`; and, for the same reasons as above, none in the
bastion's own configuration.

Known interactions: the bastion is where the players gather the evidence
of faults elsewhere, so what it sets up shapes what they see. Its
`~/.pgpass` supplies the `dba` password on every connection, which hides
a `trust` line on a database node (`pg-hba-trust-remote`) in ordinary
use; that fault's evidence connects with `PGPASSFILE=/nonexistent`.

## Checks

### Validator

`gm-validate` (players) or, for the official result,
`docker exec -u player <container> /opt/gm/validator/validate.sh` (GM,
through the exec operation: `gmctl validate`). Run as anyone but `player`
it prints `ERROR: ...` and exits 2. It checks the bastion's own invariants
only:

- `sshd` runs and listens on port 22;
- `/etc/ssh/sshd_config` is root-owned, not writable by others, and still
  has `AllowUsers player`, `PasswordAuthentication yes` and, since 0.8.0,
  `PermitEmptyPasswords yes` (`player` logs in without a password);
- `/home/player` is a directory owned by `player`, and a file can be
  created in it (a full disk shows here);
- `~/.ssh/id_ed25519` is a regular file, `player`, `0600`, and loads as a
  key (`ssh` refuses a key readable by others);
- `~/.pgpass` is a regular file, `player`, `0600` (`psql` ignores it
  otherwise), with a line for `dba`.

Output: `GREEN: ...` and exit 0, or one `RED <rule>: ...` line per broken
rule and exit 1 (capture W1-E). Everything it flags is fixed by the player
in their home, or by a container restart, which rewrites the key and
`.pgpass`. It is green from the start: the bastion carries no planted
finding.

### Health check

Healthy while `sshd` is up under s6 and listening on port 22, and, when
the web front is configured (`/run/web-front/nginx.conf` exists, which
the entrypoint writes at every start, routes or none), while `web-front`
is up and listening on port 8080. The check reads `/proc/net/tcp`, so it
leaves nothing in any log. It
does not reach the upstreams: a monitoring node that is down shows on its
own node, not here.

### Companion checks

None: the brick ships no `companion/` material.

### After deployment

`gmctl deploy` returns once the node is healthy (sshd listening), and
`gmctl validate` shows its validator. To confirm the wiring to a database
node `<db>`, run the inner hop and `psql` from the bastion as `player`
(sshd's `SetEnv` does not apply to an exec, hence `-U` and `-d`):

```sh
printf '%s\n' "ssh -o BatchMode=yes <db> true && psql -h <db> -U dba -d postgres -XAtc 'select 1'" \
  | tools/gmctl exec <dir> --playground <pg> --node <bastion> --user player
```

Exit 0 and `1` printed: the key, the host-key settings, the `dba`
password and the database node's `pg_hba.conf` all work. Then log in once
from outside on the published port, as the players will, with no password
and no key: `ssh -p <port> player@<host>` opens a shell with no prompt
(and with a terminal: an interactive login cut at once means the node
lacks `AUDIT_WRITE`).

Check the web front from outside, in every game, as the players'
browsers will (`<web port>` is the port recorded for container port
8080), with no credentials:

```sh
curl -s -o /dev/null -w '%{http_code}\n' http://<host>:<web port>/      # 200, never 401
curl -s http://<host>:<web port>/                                       # the page
```

The page opens on its Access section (the SSH command's shape, the `dba`
password and, when Grafana is routed, Grafana's login with the tools
password; the partners' row when the scenario has partners), then holds a
link per starter file the scenario provides and, with routes, their
links. Then open each `/<route>/`: a `502` means the upstream is not up
(yet), or does not serve under `/<route>/`; Grafana asks for its own
login there.

### Stack test

`sh bricks/bastion/tests/run-stack-test.sh` deploys the bastion, a
PostgreSQL node (the `postgres` image and its test fixtures) and a stub web
interface (`tests/fixtures/stub-upstream.pl`, a Perl script in
`debian:13-slim` that answers with the request it received) as a
three-service stack (`tests/stack.test.yml`, stack `gmtest-bastion`),
with the starter pack of `tests/fixtures/starter/` (a README with a table
and a `<script>`, a data policy, partners, a data register and a network
overview) and two brick pages (this brick's and the `postgres` brick's
`docs/player.md`, as `gmctl fit` delivers them). It
logs in on the published SSH port (`GMTEST_BASTION_PORT`, default 22222)
with no password and no key, the client in `BatchMode` (never asked) and
authenticated by OpenSSH's `none` method, then interactively (`ssh -tt`:
a shell on a `/dev/pts` terminal) and with `ssh -tt <command>`; checks
that root and a public key are refused, that `ssh -R` is refused, sshd's
effective settings (`permitemptypasswords yes` among them) and that
`player` alone has an empty password in `/etc/shadow`; checks the four
starter files in the home and the inner
hop by key and `psql`, replaces each node in turn (the player having
edited `~/story.md`), then checks the web front on its published port
(`GMTEST_BASTION_WEB_PORT`, default 28080), with the routes `stub=stub:9090`,
`grafana=stub:9090` and `other=stub:9091` (nothing listens there): no
401 and no challenge on any path, with no credentials; no
`/run/web-front/htpasswd` and no `auth_basic` in the configuration, no
`player_password` secret; the
stub reached under `/stub/` with the path and query unchanged, no
`Authorization` header upstream, `Host` and `X-Forwarded-Proto` set, the
stub's own challenge hidden; the home (the customer named, Access first,
with the SSH command's shape, the `dba` password, Grafana's login, user
`admin` and the tools password, while the `grafana` route exists, and the
partners' row; then Sites, Documents and Tools, its links only to the
routes, Reports, the seven documents and the two brick pages, each
answering 200 with no credentials; the inline stylesheet's light and dark
schemes); the documentation site (the README's table as an HTML table,
raw HTML omitted, the player's edits absent, GitHub heading ids, links
between starter files pointing to `/docs/`, 404 for a brick not
delivered); `jq` (on the stub's answer in Prometheus' API form, through
`curl`) and `tmux` as `player`; a pgBadger report made on `db`, copied
into `~/reports/` in one hop, listed and served with the sandbox header,
and nothing outside the folder (a link, `..`, a POST: 404); the redirect, 404, 502 on
`/other/`; nginx as `www-data`; the health check failing while the front
is stopped. Then it empties the routes (port 8080 and `tools_password`
kept): the front up with no login, the page alone, no web-interface
section or link and no Grafana login on Access, the health check green,
the data policy
copied again; then removes the data policy, the partners, the register
and the overview and sets two routes (master spec 12.1): the home lists
the two routes, Reports and the three documents, no dead link. 0.9.0:
before any Fogbank input, the `console` service down, no `/console/`, no
`/run/fogbank`, `~/.pgpass` `dba`'s line alone and `fogbank` refused (exit
1); then it mounts the initial state (`tests/fixtures/fogbank-state.json`,
capture W2 §4.7's example) and `fogbank_admin_password` (with `:`, `\`,
`'` and `&`): the state copied to `/run/fogbank/state.json` (root `0444`),
every console page rendered from it with its figures (`root:www-data`
`0440`), `/console` redirected and any other path under it 404, the home's
Sites and Tools entries, Access's managed databases row (`bookings` only,
the password HTML-escaped), `~/.pgpass`'s `admin` line for `bookings`
alone (`player`, `0600`), every read verb of `fogbank` over SSH as
`player` and its refusals (exit 1 and 2), a state rewritten as the
provider does re-rendered within seconds, pgBadger as `player` on a
fixture log (`tests/fixtures/pgbadger-sample.log`) into `~/reports/`, and
after a restart the initial state back in `/run`. The request path
(0.9.0): before any Fogbank input, `fcgiwrap` down, no `/run/fcgiwrap`
nor `/run/spool`, `/console/request` 404 and the wrapper finding no spool;
with it, `sudo -n -l` as `player` (and `sudo -l -U www-data`) listing the
wrapper alone, no member in the group `sudo`, ten other commands, users
and options refused, the modes of the rules, the wrapper and the spool,
neither `player` nor `www-data` reaching the spool, the wrapper refusing
a caller outside sudo and some thirty malformed requests (exit 2, the
reason, nothing written), a well-formed one landing as one file the
claim's own syntax check (`tools/gm/requests.py`) takes, the CLI's write
verbs (usage, the wrapper's reason, a reboot printing "submitted" then
its outcome once the state holds it, a refusal exit 1, `logs
--download`), `fcgiwrap` as `www-data` alone with its socket `0660`
`root:www-data` out of `player`'s reach and no TCP port but 22 and 8080,
a form posting the same file (origin `console`, through sudo), its page
"submitted" then the outcome, the forms' refusals (an unknown kind, a
malformed field: no sudo run, nothing written; over 4 KiB, another
method), and each server's forms on its page. 0.10.0: before any panel
input, no `/run/panel`, `/panel/request` 404, `panel` and the wrapper
saying the game has no panel, `sudo -n -l` listing both wrappers; then,
Fogbank's initial state replaced by the panel's
(`tests/fixtures/panel-state.json`), the state copied, the spool, `fcgiwrap`
up for the panel alone, the wrapper's refusals before the spool, presses
from the CLI and the form landing as files the claim's syntax takes
(origin `cli` or `console`, a choice as an object), the CLI and the
request's page following a history entry written by hand as the loop
would, the form's refusals, `panel state` and `panel history`, the
request limits off and on for the panel alone; the page from a loop's
state written by hand (`tests/fixtures/panel-state-loop.json`: a greyed
button and its reason, a running action, the history, a handout
announced on the home), the Sites entry, `/docs/panel` and
`/docs/panel-game`, and a `panel` route refused. Then removes
`issues.md`: the container refused. The
validator is green in every state that starts. It removes everything it created, volumes, configs and secrets
included. Needs a swarm manager, the bastion and postgres images built,
`debian:13-slim`, `curl`, and an OpenSSH client 8.4 or later on the host.

## Known limits

- **Starter pack copied once.** A changed starter pack in a running game
  reaches the home only on a fresh `home` volume. Deleting the marker
  (the player owns the home) re-copies only the files that are missing.
- **The page is the starter pack as handed over**, rendered at each
  container start: it never shows the players' edits, so their
  `~/README.md` may differ from it. GitHub tables only: no other GitHub
  extension (strikethrough, autolinks, task lists) is on.
- **Key and `.pgpass` rewritten** at each container start from the
  secrets; a player's edits to them do not survive a restart.
- **Single-line passwords.** A secret holding a newline fails the
  container.
- **sshd log** only in the container output (`gmctl logs`), as the web
  front's errors; the front keeps no access log.
- **Open access** (0.8.0, the owner's ruling of 2026-11-23): anyone who
  reaches the SSH port logs in as `player`, and anyone who reaches the
  web port reads every page and, in a game with Fogbank servers, posts
  the console's forms (0.9.0): the request wrapper's checks are the
  boundary between the open front and root.
- **A request left unclaimed when the bastion restarts is lost** (0.9.0,
  spec D702): the spool is on the `run` volume; the CLI's wait times out
  and the form's page stays "submitted".
- **Plain HTTP** on the web front, and the home shows the `dba` password
  and, when Grafana is routed, the tools password (Grafana's
  administrator password): anyone who reaches the web port reads them,
  and they cross the network in clear. Accepted by the owner: "We aren't
  in a true secure platform, nor a true live production system, it's
  okay to share these passwords" (access model, "Known gaps").
- **Routes fixed at start-up.** The front reads `GM_WEB_ROUTES` when the
  container starts; a changed `web_routes` needs a new render and deploy.
- **The front publishes, it does not protect.** Prometheus and the health
  page have no login of their own: through the front, and from every
  node of the game, they are open (access model, "Known gaps"). Grafana
  keeps its own login.
- **Stop timing**: s6 gives services 8 s to stop, inside Docker's default
  10 s stop grace period.
