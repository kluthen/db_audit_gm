# db_audit_gm v1.4 — Access model: the PL/pgSQL module

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02, revised 2026-12-09 for v1.3, built first; approved with it
on 2026-12-09 (spec D900).

It revises [v1.3's access model](../v1.3/access-model.md), the model in
force before v1.4 (v1.4 builds after v1.3), itself a delta on
[v1.2's](../v1.2/access-model.md). v1.3's rows on provider moves, the
replication switch and role, slots and the panel's password drop stand
unchanged. The earlier model stays in force
for v1.4 games in everything this document does not change. Where they
disagree, this one wins. It states only what the module adds or
changes, and only in a game with the module; a game without it keeps
the earlier model unchanged.

## 1. Purpose and scope

The module changes **no actor's rights on a self-hosted node**. It
makes explicit what players, the assistant and the GM do with
server-side code, which the earlier model already allowed, and it
widens **what Fogbank's provider accepts** on a managed server:

- **The players** may report a fault in server-side code, edit existing
  code, or create new code, as resolutions a sealed check accepts.
- **The game assistant** never connects to a database (as since
  v0.7): it writes the SQL that reads the code, reads what the players
  show it, and drafts code for them to run; it never runs a write. Its
  deny rules are unchanged: the module's two managed requests use
  `fogbank` verbs it is already denied.
- **The GM agent** is unchanged.
- **The provider** accepts `track_functions` as a modifiable setting,
  and plpgsql_check as an allowlisted and preloadable extension.

The fiction's access (the customer's staff, roles and partners) is
unchanged. The module's code grants `EXECUTE` to the customer's roles
as a real shop would; that is game content, and a fault may get it
wrong.

## 2. Actors

The earlier actors stand: `initiator`, `player`,
`session-participant`, `gm`, `network-visitor`, `assistant`,
`provider`, `panel`. None is added.

The **initiator** may ask, in the brief, for the module to be present;
the GM decides, as for every other part of a brief.

## 3. Role assignment and lifecycle

Unchanged. The `plpgsql` option creates no role and no secret. A game
restart reloads the module material with the rest of the node's data,
and reverts a managed server's parameter set and extensions as before.

## 4. Resources and operations (new)

| Resource | Operations |
|---|---|
| A function, procedure or trigger in a customer database | read its definition and catalog row; create, replace, alter (`SET`, owner, `SECURITY`, volatility), drop; grant or revoke `EXECUTE`; enable or disable a trigger |
| The plpgsql_check extension | create in a database; call its checks; preload it (its profiler) |
| Function statistics (`track_functions`) | read `pg_stat_user_functions`; turn on or off |
| A managed server's parameter set | gains `track_functions` and `plpgsql_check.*` on the modifiable list, plpgsql_check among the preloadable libraries |
| A managed server's extensions | gains plpgsql_check on the allowlist |

## 5. Permission matrix (new and changed rows)

| Operation | `player` | `assistant` | `gm` (agent) | `provider` |
|---|---|---|---|---|
| Read server-side code (`pg_proc`, `\sf`, `pg_get_functiondef`) | yes, on any node it may connect to | only what a player shows it; it writes the query, never runs it | yes | — |
| Create, replace, alter or drop a function, procedure or trigger on a `fixable` self-hosted node | yes, as `dba` (as before) | **no**: drafts the code, the player runs it | no during play; plants it before the hand-over | — |
| The same on a `report-only` node | **no**: reads and reports | no | as above | — |
| The same on a `fixable` managed server | yes, as the master user, on objects it owns or may alter (as before) | no | as above | — |
| `CREATE EXTENSION plpgsql_check` on a self-hosted `fixable` node | yes, as `dba` | no | — | — |
| Enable plpgsql_check on a managed server | yes, by a request, on a `fixable` server | no | — | applies it, from the allowlist |
| Set `track_functions` on a self-hosted node | yes, as `dba` (session or `ALTER SYSTEM`; as before) | no | — | — |
| Set `track_functions` on a managed server | yes, by a request on the parameter set; never by `SET` (a superuser setting) | no | — | applies it, within the modifiable list |
| Create an event trigger | yes, as `dba` on a self-hosted `fixable` node (as before); **no** on a managed server | no | plants it on a self-hosted node only | — |
| Create a function in an untrusted language | **no**: none is installed | no | no | no |

## 6. Conditions

- A module fault is planted only on a node choosing the `plpgsql`
  option; `gmctl` refuses it elsewhere.
- A player's change to server-side code is held to the node's
  `write_policy`, as any other change: `fixable` only.
- The provider applies the two new requests under v1.1's conditions:
  past the hand-over, a `fixable` server, the value or extension in its
  vocabulary, no other change in flight.
- A sealed check judges behaviour, never the code's text: a created
  replacement and an edited function are judged alike.

## 7. Denial behaviour

| Attempt | What the actor sees |
|---|---|
| A change to a function on a `report-only` node | PostgreSQL's own permission error, as for any write there |
| `SET track_functions` as the master user on a managed server | PostgreSQL's "permission denied to set parameter" |
| `CREATE EXTENSION plpgsql_check` as the master user, before it is enabled | PostgreSQL's own error; the extension is enabled by a request |
| `CREATE EVENT TRIGGER` as the master user | PostgreSQL's "must be superuser" error |
| `CREATE LANGUAGE plpython3u` or another untrusted language, anywhere | PostgreSQL's error: the language is not installed |
| A module fault planted on a node without the option | `gmctl` refuses it before anything runs |
| The assistant asked to run a change to code | it declines in-world, and gives the player the code to run |

## 8. Elevation, delegation and non-human actors

- **`SECURITY DEFINER` code** runs with its owner's rights. The
  module's healthy code pins its path and grants `EXECUTE` narrowly; a
  fault that loosens either is an elevation path **inside the
  customer's fiction**, between the customer's roles. It never reaches
  a game plane, a secret of the game, or the GM's side: the customer's
  database roles are game content.
- **plpgsql_check** runs in the database with the caller's rights; it
  adds no operating-system access. Its profiler's shared memory needs a
  preload, a seed's or a managed request's choice.
- **The GM agent's stance is unchanged.** During play, a change to
  server-side code is the players' alone.

## 9. Known gaps

- **Open by design on a self-hosted `fixable` node**, as before: the
  players are superuser, so they may also change code a fault does not
  touch, disable any trigger, or `SET session_replication_role`. A
  sealed check that judges behaviour judges the outcome, not how much
  else was changed.
- **A secret in a function body** is readable by every role that can
  connect, and reaches the assistant if a player pastes the body; its
  minimisation reminder then applies. Such secrets are the customer's
  fake credentials, planted as a trap, never a game secret.
- **A provider move** (v1.3) of a database carrying the module changes
  who owns its code: restored into managed with `--no-owner`, a definer
  function runs as `admin`, not as the superuser it ran as. That is the
  customer's fiction, within `admin`'s rights; the move's trap
  catalogue names it.
- **A definer fault with `CREATE` on `public` granted back to
  `PUBLIC`** lets any customer role shadow names; accepted as game
  content, on the trust line the earlier model draws.

## 10. Changes from the earlier model

- Resources and operations on server-side code, plpgsql_check and
  function statistics made explicit (4, 5); no right added on a
  self-hosted node.
- On a managed server: `track_functions` modifiable, plpgsql_check
  enableable and preloadable, by the players' requests through the
  provider.
- The `plpgsql` option as a planting condition (6).
- No new actor; the assistant's and the GM's stances unchanged, the
  assistant's deny rules (v1.3's included) unchanged.
