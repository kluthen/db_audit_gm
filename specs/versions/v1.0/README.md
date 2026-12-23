# v1.0 — first release

Status: **released on 2026-11-24**, on the owner's word ("ok we will tag
v1.0 and we will begin working on v1.1"; D674): the annotated tag
`v1.0` on `main` `2a310a4`, published from `dev` `1dae627`. No master
spec, no build plan and no release gate of its own: v1.0 is reached
through v0.1 to v0.7 (below), with the bastion's open access and the
game assistant's revision built on `dev` after v0.7 (D675, D676). Its
gating checks are carried to v1.1's release gate, not waived
([what its open items become](#what-its-open-items-become)); *after
v1.1's release, on 2026-12-07, the owner dropped them (D838)*. Its
working record was archived on 2026-12-23 in
[archive/v1.0/](../../archive/v1.0/README.md);
[junior-week-notes.md](junior-week-notes.md) stays live until its notes
are parsed into issues and decisions.
Fogbank Cloud, briefly placed here (D625), is v1.1 (D643).

## Scope

The first release (D4) supports and runs a complex scenario:

```
producer -> database -> transformation -> database -> consumer
            + monitoring tools on the stack
            + the bastion
```

How the scenario format and brick model express this topology is in
[formats.md](../../formats.md) ("Expressing the v1.0 pipeline").

## How it is reached

The owner believes v0.2 to v0.5 "should be sufficient to achieve v1.0"
(D47); v0.6 has since been added (D71), and v0.7 (D549):

| Pipeline part | Arrives in |
|---|---|
| Bastion, one database, the GM stance, the formats | [v0.1](../v0.1/README.md) |
| Monitoring tools | [v0.2](../v0.2/README.md) |
| Producer, consumer | [v0.3](../v0.3/README.md) |
| Transformation, second database; the shop domain, data governance's first cut | [v0.4](../v0.4/README.md) |
| Domain definition, the veterinary clinic's domains, and the faults, topology, monitoring and brick options it needs (D233) | [v0.5](../v0.5/README.md) |
| The bastion as the players' main activity point; the game's home page (D233, D480) | [v0.6](../v0.6/README.md) |
| The game assistant, a player-side helper; the repository in game mode (D549) | [v0.7](../v0.7/README.md) |
| The bastion's open access, the home's Access section; the assistant's direct reads and quieter coaching (D675, D676) | `dev` after v0.7, in v1.0 itself ([below](#release-notes)) |

Which technology fills each role is decided version by version (O11,
closed by D645 and D650 once v1.2 set which old engine comes first).

## Gaps between "v0.2–v0.6 is sufficient" and v1.0

Every part of the pipeline has a version. What has no version yet, and may
be needed for v1.0, is put to the owner (where each stands at the
release: [below](#what-its-open-items-become)):

- **Multi-host and the registry** (O46, resolved by D128; images copied
  between hosts, no registry, D149). v0.1 runs on one host and
  deferred both. A full pipeline with monitoring may not fit one laptop,
  and classroom swarms were a hosting target from the start. v0.3 brings
  multi-host (D128). Classroom swarms of student laptops get fake
  aging from v0.6: a quick game ages on the class's own hosts (D489,
  D493). The copy of aged volumes D125 waited for is no longer planned.
- **Generating scenarios** (O47). The GM designing a scenario from a
  partial or empty brief and filling the blanks is settled as a capability
  (D16), placed in v1.0 on 2026-10-31 (D248, closing O47); v0.5 prepares
  for it (domains, the clinic's topology).
- **Aging and the solvability probe** (O48). Both were deferred from v0.1;
  load (v0.3) and generated scenarios need them. Aging enters in v0.3, in
  real time (D114); v0.6 adds fake aging for quick games beside it
  (D489); the probe as a gate is still unplaced.
- **Backup tooling** (O49). Backup tools and the backup-tooling fault
  families (D17) are in no version, although backups were a founding
  example of the project and the v0.1 goal speaks of "investigating a
  backup".

## Release notes

Released 2026-11-24 (D674). `main` `2a310a4` was published from `dev`
`1dae627` on 2026-11-23 and pushed before the junior week's Tuesday
game; the tag `v1.0` (on origin) was set on the owner's word the next
day, during the week.

**What v1.0 is**: the full pipeline scenario above, built across v0.3 to
v0.5, played from the bastion's home page with fake aging beside real
aging (v0.6), with the game assistant and the repository played from in
game mode (v0.7). Each version's own notes are on its page.

**Since v0.7's release** (2026-11-22):

- **The bastion's open access**, `bastion` 0.8.0 (D675; `d467c23`,
  merged `89e6ad9`), the owner's ruling after the junior week's first
  game: SSH as `player` with no password (OpenSSH's `none` method: an
  empty password, `PermitEmptyPasswords yes`, `UsePAM no`; still
  `AllowUsers player`, no root, no keys, no forwarding) and the web front
  with no login. The secret `player_password` is gone; `tools_password`
  stays, Grafana's administrator password only. The home page opens on
  an Access section (`<section id="access">`) listing every credential
  the players' tools need: the SSH command's shape, the site, the inner
  hops' key, PostgreSQL's `dba` and its password, each route's login
  (Grafana: `admin` and the tools password), where the partners'
  credentials are. A soft stylesheet on every page. `AUDIT_WRITE` added:
  sshd writes a Linux audit record for a terminal session, and without
  it an interactive login was cut at once (Monday's defect). Only the
  bastion's access changed: the inner hops, every other node and their
  hardening stay. Every scenario pins `bastion` 0.8.0.
- **The game assistant's revision** (D676; `cfb9a70`, both dialects):
  it reads the bastion as `player` directly, one read-only command at a
  time over `ssh`, the player's shared connection optional; it still
  never reads the web front. As a coach it holds back its own analysis:
  on an output the player shows, it asks first and teaches how to read
  it, pointing to one or two places, never its reading of the whole; on
  the player's own reading, at most one pointer they didn't ask for;
  what the player hasn't raised stays theirs to find; short answers,
  one step at a time.
- **ISS-009's fix** before the junior week (D618–D620), published to
  `main` `f9de8dc` on 2026-11-22.

**Known limits at the release**:

- No release gate ran (the list dropped on 2026-12-07, D838): the gating list, the junior week's rows and the
  separate session's items are v1.1's release gate's now (D674; below).
- Open access opens the bastion to anyone who reaches its ports, before
  the hand-over too (O329, closed by D686: accepted on the trust line;
  [below](#access-at-the-release)).
- Monday's junior-week notes (startup friction, the GM's markup in its
  replies, the seed visible in `pg_stat_statements`, the players' change
  times) are raw until the week is parsed
  ([junior-week-notes.md](junior-week-notes.md)).
- ISS-010 targets v0.8, a version that will not come after v1.0; it is
  retargeted when the week is parsed (proposed: v1.1). O298 stays open
  until a build touching the clinic loads pgaudit (D601).

## Access at the release

v1.0 has no access model of its own. The one in force at its release is
[v0.7's](../v0.7/access-model.md) (with its baselines back to v0.5's),
changed by D675 and D676 as follows; v1.1's access model is a delta on
this state.

- **`player`**: from the hand-over the players get the bastion's address
  and its two ports, no password; every credential their tools need is
  on the home's Access section.
- **`network-visitor`** (anyone who can reach the hosts' networks): now
  reaches the bastion as `player`, by SSH and on the front, and through
  the Access section the `dba` role on every database in the players'
  scope and Grafana's administrator. The rows that said "no: basic
  authentication", or "anyone holding the handed-over passwords is
  acting as a `player`", now read: anyone who reaches the bastion's ports
  is acting as a `player`, before the hand-over too (the bastion is up
  from deployment, through the aging). A known gap, accepted on the trust
  line (D13); the ports are reached from the playground's network only,
  never published beyond it (D686, closing O329).
- **Denial behaviour**: the front's HTTP 401 without the tools password
  is gone; Grafana keeps its own login. An SSH login asks for nothing.
- **Known gaps changed**: the front's plain HTTP no longer carries a
  front password, only Grafana's login; the tools password still makes
  the players Grafana's administrators (D94), and it is now shown on the
  home to whoever reaches the front.
- **The `assistant`** (D676) acts within the `player`'s access directly,
  not through the player's shared connection; it is handed nothing,
  since the bastion asks for nothing. Its rows stand otherwise: the web
  front is still "no, by stance", now because the home lists every
  credential of the game.

The released documents keep their approved text: the
[v0.7 master spec](../v0.7/master-spec.md) 6.3, 6.4 ("the bastion takes
passwords only", the shared socket) and 6.12 (the coach), the
[v0.7 access model](../v0.7/access-model.md) 2, 4 and 5, and the earlier
statements of the bastion password and the front's basic authentication
([v0.1](../v0.1/master-spec.md) 9.2, [v0.2](../v0.2/master-spec.md) 7.6,
[v0.4](../v0.4/master-spec.md) 7.3, [v0.6](../v0.6/master-spec.md) 7.1
and 7.8, and their access models) are superseded by this section, as a
later version's document supersedes an earlier one's. v0.7's two
documents carry a note pointing here. The living documents state the
current access:
[planes-and-access.md](../../planes-and-access.md#credentials-and-the-way-in-d31).

## What its open items become

Nothing is waived. What v1.0's page left open, at the release (D674):

- **A definition of done**: none was set; v1.0 is released on the
  owner's word.
- **Its gate**: the roadmap's [v1.0 gating](../README.md#v10-gating)
  list, whole, is **carried to v1.1's release gate**: D311's two-host
  runs, rehearsal and stance check-list, D312's long-running tests, D313,
  D314's clinic checks, v0.6's additions (D509, D597, D598), v0.7's
  (D566) and OpenCode's live rerun (O305). The junior week keeps
  running (Wednesday to Friday, 2026-11-25 to 27); its evidence is
  judged after Friday against v1.1's gate, by the rows of
  [gating-junior-week.md](../../archive/v1.0/gating-junior-week.md) 4.1, and what it
  leaves (its section 6) is a separate session before that gate. O306,
  O310 and O312 stand as written; O311 (whether the week counts as the
  aged run) is now asked of v1.1's gate. *2026-12-07, after v1.1's
  release:* v1.1's gate ran none of it, and the owner dropped the list
  (D838); no later gate owes it, and O305, O306 and O310–O312 are
  closed.
- **The gaps above**: multi-host is in (v0.3, D128); aging is in (v0.3,
  v0.6). Generating scenarios (D248) got no build of its own: the GM
  generates from a brief with the skills v0.5 to v0.7 shipped, as the
  junior week's GM did (three domains, five scenarios), which the week's
  judgement reads (gating-junior-week.md 7); carried. The solvability
  probe as a gate (O20, O48) and backup tooling (O49): carried,
  unplaced.
- **The questions** O2, O20, O29, O30, O38 and O5: carried, unplaced,
  still in the [register](../../open-questions.md). O32 was closed at
  v0.6 (D503: English everywhere).
- **The items v0.5 moved "probably v1.0+"** (D233): v1.0 took none; they
  stay in the roadmap's
  [deferred list](../README.md#deferred-from-v05-d233-d237), unplaced.

## Fogbank Cloud

Placed in v1.0 on 2026-11-24 (D625), then made its own version the same
day: **v1.1**, built once v1.0 is released (D643). v1.0 ships without
it. Its master spec, access model, build plan, drafts and example
scenario are on [v1.1's page](../v1.1/README.md).

## Archive

Done on 2026-12-23: [archive/v1.0/](../../archive/v1.0/README.md) holds
the junior week's gating plan (dropped, D838), decisions D616–D624,
D674–D676 and D838, and the closed questions. The week's raw notes,
[junior-week-notes.md](junior-week-notes.md), stay here: they are not
parsed yet, and no gating digest is owed.

## Beyond v1.0

- The GM playing the customer during the game, and the GM giving hints
  (with node resets and extra time): both out of v1.0 scope (D48).
- Other databases and tools: TimescaleDB, columnar databases, MySQL and
  others (D47).
- What v0.5 moved later, "probably v1.0+" or with no version set (D233,
  D237): listed in the
  [roadmap](../README.md#deferred-from-v05-d233-d237).
- From v1.0 to v2, DBA work with bits of devops: a periodic report run
  on a spawned instance (D269), major-version upgrades, hotfixes, moving
  from one database provider to another, setting up replication (D272;
  [roadmap](../README.md#v10-to-v2-dba-work-with-bits-of-devops-d272)).
- **[v1.2](../v1.2/README.md)**, named by the owner on 2026-11-24 (D656):
  several versions of a tool (PostgreSQL 13 beside 19), the players'
  control panel, and change missions (replication set-up, a major
  upgrade, a schema-to-schema migration), with measured downtime;
  approved 2026-11-24 (D670), built after v1.1. MySQL is later, version
  not set (D672); provider moves are to be discussed at v1.3 (D677).
  v1.1 is Fogbank Cloud ([its page](../v1.1/README.md)).
