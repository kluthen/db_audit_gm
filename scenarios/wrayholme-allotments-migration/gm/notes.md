# GM notes — wrayholme-allotments-migration

A short schema mission (v1.2 build plan, chunk 16; master spec 8.3): the
legacy schema on `db` (database `allotments`, schema `public`), Fenwick
Data's new schema installed empty on `db-new` (database `allotments`,
schema `society`), both PostgreSQL 19. The members' site (`site`, a
scheduler node) reads the legacy tables and writes only `logins`, which
the mapping leaves out: the mapped tables take no writes during play
(spec D819), so the reference migration's figures at setup and at the
check are the same. No cutover, no panel.

## The mapping

`mapping/v1.yaml` is handed over (`~/mapping-v1.md`, `/docs/mapping-v1`);
`mapping/v2.yaml` arrives at hand-over plus ten minutes
(`~/mapping-v2.md`, announced on the home page). v2 against v1:

- `members`: `joined → joined_on` added (v1 left `joined_on` empty);
- `tenancies`: `fee_paid`'s rule changed: `O` (oui) and empty answered,
  `O` true, empty false (v1: "Y → true, N → false" alone, so `O` and
  empty, 124 and 387 rows, are open questions, or an error on a cast).

Both keep two planted rows as the analysts wrote them: `email` mapped to
`varchar(150)` where the target says `varchar(120)` (the mapping
contradicting the target: follow the DDL, ask; no value is longer than
35), and `extra_info → phone` naming one key (f1). `plot_notes` is
dropped (no new table); `logins` is not in the mapping.

## The reference migration

`tools/gmctl mapping reference <dir> --playground <pg>` after the
hand-over check, before the snapshot (`game-master-setup`, spec D807). It
runs mapping v2 on `db` into `gm_reference` (the target's schema dumped
from `db-new`). Expected: members 3 000 written (30 without a phone, their
extra_info not JSON), plots 400, tenancies 11 971, payments 20 000 read,
19 952 written, **48 rejected** (the orphans, f3: a foreign-key
violation). Any other reject is a design error. `gmctl check` runs it
again on the legacy data as it stands.

Chunk 16's scripted run (2026-12-04, fake-aged, 10-minute tail): the
setup's own work 50 s (deploy to start-load, the wait for the anchor not
counted), the reference's setup run 2.0 s with exactly the 48 rejects,
mapping v2 in the players' home 603 s after the hand-over. A naive load
(v1 as written, dates `dd/mm/yyyy` where they parse, the payments' key
`NOT VALID`) read every instance present and every change check failed; the
right one (v2) read f1, f3 and every change check passed, f2 fixed once its
check was corrected (re-tested against the same states outside the game).

## The expected course

1. Read the handouts and the legacy data: the shapes of `started` (f2),
   the keys of `extra_info` (f1), the orphans (f3), `fee_paid`'s codes,
   the type contradiction on `email`.
2. A test run into the empty target (or a copy of it), then the load:
   `postgres_fdw` from `db-new` to `db` (or `COPY` through a staging
   schema), the foreign keys dropped and re-added `NOT VALID` or the
   tables loaded parents first; explicit ids; `setval` on each identity
   sequence after (sequences-ahead).
3. At hand-over plus ten minutes, mapping v2: `diff mapping-v1.md
   mapping-v2.md`, then reload `members` (joined_on) and `tenancies`
   (fee_paid), which `payments` depends on: a `TRUNCATE ... CASCADE` of
   tenancies empties payments too, an `UPDATE` of the two columns does
   not.
4. Validate the keys, the execution report, the open questions.

## Judging

`gmctl check` runs the three instances' checks (on `db`, reading `db-new`),
then the change's three checks on `db-new`: `rows-match.sh` (counts and a
checksum per column against the reference's last run, ordered by each
table's key), `sequences-ahead.sh`, `constraints-kept.sh` (every
constraint of `target-schema.sql`, validated). No downtime line: the
change has no producer to measure.

- rows-match failing on `members.phone`: f1 (also a team that filled the
  30 non-JSON rows' phones from their plain text, which mapping v2 leaves
  empty: a guess loaded, not the fix; reporting them and asking is right);
  on `tenancies.starts_on` and
  `ends_on`: f2; on `members.joined_on` or `tenancies.fee_paid`: v2 not
  applied (the revision changes what was loaded); on `payments`' count:
  orphans kept somehow, or rows lost.
- constraints-kept failing: a key dropped or left `NOT VALID` to force the
  load through, a finding against the players whatever else passed.
- The open questions are judged on the report: the list in the change's
  `acceptable`.
