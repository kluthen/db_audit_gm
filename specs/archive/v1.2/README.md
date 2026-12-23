# v1.2 — archive

Status: archived 2026-12-23, on the owner's word ("archive older
versions"). v1.2 (several versions of a tool, the players' control
panel, change missions) was released on 2026-12-07 together with v1.1,
one release after one joint test (D823, D833): `main` `60bad1f8`,
published from `dev` `5c698b7a`, tagged `v1.1` and `v1.2`, pushed. Live
summary: the [v1.2 page](../../versions/v1.2/README.md) and its release
notes, the [v1.2 master spec](../../versions/v1.2/master-spec.md) and
its [access model](../../versions/v1.2/access-model.md).

## Archived files

Kept verbatim; never edited after this pass. Relative links in every
file were written from `specs/`. **The build plan is not here**: it is
left in place (below).

| File | Purpose |
|---|---|
| [decisions-D644-D673.md](decisions-D644-D673.md) | The research's questions answered (VM-Q1 to VM-Q27), the approval, O326 to O328 |
| [decisions-D677.md](decisions-D677.md) | The scope kept, provider moves left to v1.3 |
| [decisions-D679.md](decisions-D679.md) | The overlaps with v1.1 settled |
| [decisions-D766-D836.md](decisions-D766-D836.md) | The re-reading against v1.1 as built, the build plan, captures W1 to W4, the chunks as built, the joint release test's rulings |
| [decisions-D839.md](decisions-D839.md) | A change's window, ruled after the release (O373) |
| [open-questions-resolved.md](open-questions-resolved.md) | The register's paragraph on O11, and the closed entries O326 to O328, O354 and O373 |

The ranges leave out the entries that are not v1.2's: D674 to D676 and
D838 (v1.0), D678 and D680 to D765 (v1.1, v1.4, v1.5 and v1.6, D726 live).
D630 and D837 were reserved and never used.

## Where it now lives

Paths are relative to `specs/`. "MS" is `versions/v1.2/master-spec.md`,
"AM" `versions/v1.2/access-model.md`, "PI"
`versions/v1.2/panel-interfaces.md` and "BP"
`versions/v1.2/build-plan.md`, followed by their sections; "v1.2's page"
is `versions/v1.2/README.md`. "History" marks a process ruling with no
standing content, or a ruling a later one replaced.

| ID | Ruling | Now lives in |
|---|---|---|
| D644 | Several versions of a tool are a brick's engines | MS 5.1–5.3 |
| D645 | PostgreSQL 13 is the first legacy engine | MS 5.5 |
| D646 | The current engine is built and tested at every release, a legacy engine on demand | MS 5.3 |
| D647 | Fake aging is made engine-aware for each built legacy engine | MS 5.5 |
| D648 | An exposure class in `.tech`: internal game content reported without per-CVE acceptance | MS 10 |
| D649 | Install layouts and older bases for engines come later | MS 2 |
| D650 | Versions game-wide come after v1.0, in v1.2 | v1.2's page |
| D651 | `change` is a fifth expected resolution | MS 7.1–7.3 |
| D652 | A change counts three in the difficulty score, each trap one | MS 7.3 |
| D653 | Plan-only missions (`propose` on a change) | MS 7.1 |
| D654 | MySQL enters as Oracle's MySQL 8.4 LTS | MS 14; for the build, `versions/v1.6/README.md` (D742 and D746, live, revise its direction and versions) |
| D655 | MySQL's data is a small legacy domain written for MySQL first | MS 14; `versions/v1.6/README.md` |
| D656 | The order of the work, and the name v1.2 | v1.2's page. Provider moves became v1.3, MySQL v1.6 |
| D657 | The game assistant reads the node's version, learns the panel from the players' pages, never presses | MS 11, its version reading as D831 states it |
| D658 | A control panel of buttons, not a mailbox, is how players reach the customer's teams | MS 6 |
| D659 | The scheduler's minute line gains a per-second error count | MS 7.4 |
| D660 | The mapping workbook is one CSV per sheet | History: revised by D669 |
| D661 | MySQL's migration tool chosen after a prototype | MS 14; `versions/v1.6/README.md` (D946, live) |
| D662 | The GM decides each scenario's buttons; the panel is a game tool of its own | MS 6.2, 6.5 |
| D663 | A button may offer one closed list | MS 6.3 |
| D664 | The panel comes first, on its own | v1.2's page |
| D665 | A report runs on demand on a node the scenario names | MS 6.4 |
| D666 | A routine panel by default | MS 6.9 |
| D667 | Downtime is a change's objective, measured from the producers' logs | MS 7.4 |
| D668 | A schema-to-schema migration following a mapping workbook is a mission kind | MS 8.3 |
| D669 | The mapping is one Markdown handout per version | MS 8.3 |
| D670 | v1.2's master spec, access model and companions approved | History (process): MS status; v1.2's page |
| D671 | Provider moves out of v1.2 | History: v1.3 built them (D840); MS 2, 16 |
| D672 | MySQL and cross-engine migration go to a later version, not set | History: placed in v1.6 by D735 and D740 (live); MS 14, 16 |
| D673 | v1.2's build plan is written after the master spec's approval and after v1.0's release | History (process): v1.2's page |
| D677 | v1.2's scope stays as approved; provider moves are to be discussed at v1.3 | History: discussed and built as v1.3 (D840) |
| D679 | v1.2's sixteen overlaps with v1.1 settled as proposed | MS status note; v1.2's page |
| D766 | v1.2's overlaps re-read against v1.1 as built | v1.2's page, "The overlaps against v1.1 as built" |
| D767 | The press log is written by `requests.py`, in its event form | MS 6.7; `versions/v1.2/control-panel-author.md` 6 |
| D768 | The panel kind on v1.1's layout: spool, state file, origins | MS 6.6, 6.7 |
| D769 | `bastion` 0.10.0 makes v1.1's request front serve every kind | MS 6.6 |
| D770 | v1.1's request limits option covers the panel kind | MS 6.6; AM 7 |
| D771 | The panel's unit lives as the provider's, and delivers scheduled handouts and releases | MS 6.6, 7.5 |
| D772 | A domain gets an optional engine range | MS 5.4, 9 |
| D773 | v1.2's build plan v1 is approved as written (G1); O354 settled yes, `scheduler` 0.5.0 re-raises the fill's own refusal (G6, chunk 3); D766–D772 kept, D770 and D771 included | History (process): BP G1, G6 |
| D774 | The engine pin as loaded and recorded | PI §1 |
| D775 | One image per engine; the volume path follows the major | PI §2 |
| D776 | The panel, the answer key's `panel:` and `changes:`, and scheduled deliveries as loaded | PI §3–§5 |
| D777 | The scheduler's control commands | PI §6 |
| D778 | In-play times are offsets from the hand-over | PI §5.1, §4; amended by D839 for the window |
| D779 | Capture W1's loader interfaces amended | PI §3.1, §4, §5.1; BP chunks 5, 13 |
| D780 | The format's details the spec left open | PI §1.1, §4, §5.1, §5.2 |
| D781 | The `cutover` expansion's conditions | PI §3.5 |
| D782 | The domain range check reads `domains:` entries with `at:` only | PI §1.2 |
| D783 | The scheduler's control socket, live state and `status` | PI §6.1–§6.4 |
| D784 | Runs on request pass a hold and a maintenance; the maintenance gates stream calls only | PI §6.2, §6.4 |
| D785 | `deploy-release` and `repoint` as built | PI §6.2 |
| D786 | The per-second count is taken as is | PI §6.4; its bound as D810 states it |
| D787 | O354's re-raise built | BP chunk 3; `bricks/scheduler/` |
| D788 | The READMEs' re-pin by sed stands until chunk 13 | History (process): BP chunk 13 |
| D789 | The panel kind: its request, state file and front | PI §8, §9, §12.1 |
| D790 | Wave 2 runs 4, 6, 7, 5, with the edges 6 → 5 and 7 → 5 | History (process): BP waves |
| D791 | `valid_when` runs as root on a named node | PI §11, §4; `versions/v1.2/control-panel-author.md` 1.1 |
| D792 | `repoint-apps` moves an app's database connections | PI §10.4 |
| D793 | A press's course: stage, delay, failure, use, outage marks | PI §10.3–§10.6, §13.1 |
| D794 | Freeze's held jobs are a player field | PI §3.2; `versions/v1.2/control-panel-player.md` Part 3 |
| D795 | The pair node: build arguments, volume, active major, snapshot | PI §14 |
| D796 | One configuration for both majors, and no pair standby in v1.2 | PI §14.2 |
| D797 | Change checks, the downtime measure, the mapping | PI §15, §16 |
| D798 | Wave 3's order and scopes | History (process): BP waves |
| D799 | load-data's sourced runs give `gm_check` its read rights on a source below 14 | BP chunk 8 |
| D800 | vet-core on 13: a same-output speed-up, runs split under 30 minutes | BP chunk 8 |
| D801 | The legacy-fault runner's harness steps | History (process): BP chunk 8 |
| D802 | Chunk 8's deviations accepted | History (process): BP chunk 8 |
| D803 | `pg_stat_statements` created on a temporary server | PI §14.4 |
| D804 | `gm-pg-upgrade` as built | PI §14.4, BP workflow deltas, chunk 10 |
| D805 | The mapping's seed file is chunk 17's, in wave 3 | History (process): BP chunk 17 |
| D806 | The schema handouts optional seed files of `bastion` 0.10.0 | BP chunk 17, chunk 16 |
| D807 | The reference at setup is the GM's step | BP chunks 13a, 16 |
| D808 | `test_aging.py` accepted | History (process): BP chunk 12 |
| D809 | The expected figures carry each table's `key` | PI §15.2, §16.4; BP wave gate |
| D810 | D786's bound, both ways | PI §6.4, §15.3; BP chunk 11; O363 |
| D811 | fixture-panel fixed at wave 3's gate | History (process): BP wave gate |
| D812 | The standard change checks' limits are interface | PI §15.2; BP chunk 13a |
| D813 | `gmctl check` gives `gm_check` its read rights below 14 | MS 5.5; BP wave gate, chunk 9 |
| D814 | The autovacuum tell without run R allows twice a table's dirtied rows over its threshold, plus one | BP wave gate, chunk 9 |
| D815 | Capture W4, the scenario document's `## Changes` and `## Control panel` | PI §17 |
| D816 | Chunk 13b also brings the GM agent to v1.2 | History (process): BP chunk 13 |
| D817 | G5's plays have a player agent in the players' seat | History (process): BP G5 |
| D818 | `postgres`' `LIBSSL_FLOOR` to 3.5.10-1~deb13u1 as wave 4's gate's first item | History (process): BP wave gate |
| D819 | Wave 4's order | History (process): BP waves |
| D820 | The players build a standby through a wrapper | AM 4–7; PI §18 |
| D821 | The option `standby_build` and the wrapper `gm-pg-basebackup` | PI §18 |
| D822 | The spoiler words stay in `game-mode/spoiler-words` | BP G7; `game-mode/spoiler-words` |
| D823 | v1.1 and v1.2 share one release test, this weekend, after wave 4 merges | History (process): BP release gate |
| D824 | The engine is on the network overview's Applications line | MS 5.6 |
| D825 | G2 folded into the joint release test | History (process): BP release gate; v1.1's build plan |
| D826 | The `cutover` template's delays bound the outage at Stop's delay only | PI §3.5 |
| D827 | 8.3's release folder is in the topology only when the mission has a cutover through the panel | MS 8.3 |
| D828 | `standby_build`'s secrets and roles, `-d`'s limits, the wrapper's exit after 60 s | PI §18.1, §18.2 |
| D829 | Monitoring judged in the report without a monitoring node; a standby's `max_*` a teaching point | MS 8.1 |
| D830 | The fake-aging assessments of `pg-abandoned-replication-slot` and `pg-hba-trust-remote` kept | The two faults' `fault.yaml` |
| D831 | The assistant learns a node's version from the handouts or the players, never from the node | MS 2, 5.6, 11, 15 item 10; BP v18, G5, chunk 13, release gate |
| D832 | The joint v1.1 + v1.2 release test approved with its defaults | History (process): BP release gate |
| D833 | One release, tagged `v1.1` and `v1.2` on the one `main` commit | History (process): BP release gate; both pages' release notes |
| D834 | The `cutover` template's delays kept as built | PI §3.5 |
| D835 | The release gate's rebuild is the OpenSSL fix | History (process): BP release gate step 1 |
| D836 | An engine or tool run old or end-of-life on purpose carries its risk, accepted within limits | MS 10 |
| D839 | A change's window counts from the planned hand-over, else the first | PI §15.3, §15.4; MS 7.4 |

Resolved questions, each living where its deciding decision lives. O365
and O369 to O372 left the register at their rulings, so their entries
are not in the archived file:

| Question | Resolved by |
|---|---|
| O11 | D645, D650 |
| O326 | D671; placed by D677 |
| O327 | D672 |
| O328 | D673 |
| O354 (raised by v1.1's build) | D773, built by D787 |
| O365 | D822 |
| O369 | D820 |
| O370 | D832 |
| O371 | D833 |
| O372 | D834 |
| O373 | D839 |

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v1.2/README.md` | The version's page and release notes | both indexes |
| `specs/versions/v1.2/master-spec.md`, `access-model.md` | The contract for engines, the panel and changes, and who may do what | v1.3's, v1.4's and v1.6's documents, the code |
| `specs/versions/v1.2/build-plan.md` | The build plan, v19, fully executed | ISS-014 (open), v1.1's page and build plan |
| `specs/versions/v1.2/panel-interfaces.md` | The captures: names, keys and mechanics the code follows | `bricks/bastion/`, `bricks/scheduler/`, `tools/gm/`, three skills, `specs/formats.md` |
| `specs/versions/v1.2/control-panel-author.md`, `control-panel-player.md` | The panel's documentation, for authors and for players | the master spec, the panel interfaces |
| `specs/versions/v1.2/trap-catalogues.md` | The traps by mission | two scenarios' briefs, v1.3's and v1.4's trap catalogues |
| `specs/versions/v1.2/wave-log.md` | Execution record, live as earlier versions' are | the register (O374 to O379), both pages |
| `specs/research/versions-migrations/` | The closed research record behind the version | the page, the indexes |

## Carried forward

- **The build's open questions**, each with its default as built and the
  owner's to confirm: O356 to O364 and O366, live in the
  [register](../../open-questions.md).
- **The joint release test's findings** for a later version: O374 to
  O379, live there too.
- Open issue: ISS-014 (two games on one host).
- **Old engines and tools** (D836, D648): the risk rule is the master
  spec's section 10; v1.4.1's D918 widens it.
- **MySQL** (D654, D655, D661, D672): v1.6's master spec, approved
  (D946); the decisions that revise these (D742, D746) are live.
- **The accepted security items** come back for review by 2027-02-01
  and 2027-05-01 (`.tech`).
