# Issues

Tracked problems in db_audit_gm. Filed and kept with the
`issue_management` skill. List them with `issues`.

## Index

| Ref | File | Severity | Status | Summary |
|---|---|---|---|---|
| ISS-020 | [ISS-020_20261209_aldermoor_backup_check_unshifted_vs_shifted_backup.md](ISS-020_20261209_aldermoor_backup_check_unshifted_vs_shifted_backup.md) | Low | Open | aldermoor's health-node backup checks run at 06:30 UTC unmoved, while the base backups they check move with the offset; at a negative offset they'd report a missing backup daily |
| ISS-019 | [ISS-019_20261209_skerrow_sailing_times_utc_not_local.md](ISS-019_20261209_skerrow_sailing_times_utc_not_local.md) | Low | Open | the skerrow scenarios' sailings are built in UTC, ignoring the customer's time zone (9 h off locally); a fix needs `bookings.sql` and the booking app's day queries changed together |
| ISS-018 | [ISS-018_20261209_throwaway_game_id_needs_hand_edited_copy.md](ISS-018_20261209_throwaway_game_id_needs_hand_edited_copy.md) | Low | Open | a scenario or fixture played under a throwaway game id needs `id:` and the answer key's `scenario.id` hand-edited in a copy, and leaves the overview stale; nothing says so |
| ISS-017 | [ISS-017_20261209_old_node_no_writes_fixed_sample_misses_light_writes.md](ISS-017_20261209_old_node_no_writes_fixed_sample_misses_light_writes.md) | Low | Open | `old-node-no-writes` samples a fixed 15 s: reads "no writes" on a quiet source, and counts a kept reverse replication's writes as the application's |
| ISS-016 | [ISS-016_20261209_fake_aging_pgwatch_refused_only_at_fill.md](ISS-016_20261209_fake_aging_pgwatch_refused_only_at_fill.md) | Medium | Open | a fake-aged scenario with a pgwatch node passes render and its document, then `gmctl fill` refuses it |

| ISS-015 | [ISS-015_20261209_managed_initialize_restart_races_load_data.md](ISS-015_20261209_managed_initialize_restart_races_load_data.md) | Medium | Open | a managed server restarted by the provider's first round can race `load-data` |
| ISS-014 | [ISS-014_20261205_two_games_one_host_web_port_8080.md](ISS-014_20261205_two_games_one_host_web_port_8080.md) | Medium | Open | two games can't run side by side on one host: every bastion's web front needs host port 8080, and `fit` accepts the pair anyway |
| ISS-013 | [ISS-013_20261202_fogbank_extension_default_database_unnamed.md](ISS-013_20261202_fogbank_extension_default_database_unnamed.md) | Low | Open | `fogbank show` and the console list an extension enabled with no database as "the default database" without naming it (`postgres`) |
| ISS-012 | [ISS-012_20261126_gm_session_shows_bundled_design_doctor.md](ISS-012_20261126_gm_session_shows_bundled_design_doctor.md) | Low | Open | the GM's session under `tools/play gm` shows the bundled `design` and `doctor` skills besides the known `plugin-authoring`; the generated settings don't turn them off |
| ISS-011 | [ISS-011_20261122_aldermoor_no_fake_aging_figures.md](ISS-011_20261122_aldermoor_no_fake_aging_figures.md) | Low | Open | aldermoor-centre has no fake aging measured figures (7 `service-times.yaml`, 4 `wal-rate.yaml`), so a fake game of it is refused; calibrate after the junior week |
| ISS-010 | [ISS-010_20261122_scenario_document_template_remaining_gaps.md](ISS-010_20261122_scenario_document_template_remaining_gaps.md) | Medium | Open | the scenario-document template's remaining gaps (audit items 13-20), the fixtures still v0.6 with no committed generator, nothing checking the document against the files |
| ISS-009 | [ISS-009_20261120_scenario_document_template_gaps.md](ISS-009_20261120_scenario_document_template_gaps.md) | Medium | Resolved | the scenario-document template has no case for node `options:`/`standby_of:`, a `domains:` scenario's classification and databases, an empty `pg_cron` table; regenerated documents drop them |
| ISS-008 | [ISS-008_20261119_fake_game_unset_signature_parameter_silent.md](ISS-008_20261119_fake_game_unset_signature_parameter_silent.md) | Medium | Open | a fake game's instance leaving a history signature's optional `database` unset loses that series from the forged past, silently; nothing refuses it |
| ISS-007 | [ISS-007_20261119_fill_queue_plan_ignores_hider_planting.md](ISS-007_20261119_fill_queue_plan_ignores_hider_planting.md) | Low | Open | the fill drops a hidden fault's `queue` entry from T0, ignoring when the hiding instance is planted (D543); no covered fault uses `suppressed_by` |
| ISS-006 | [ISS-006_20261116_health_check_stack_test_cron_race.md](ISS-006_20261116_health_check_stack_test_cron_race.md) | Medium | In Progress | health-check stack test flaky: report-only redeploy runs gm-validate before the cron daemon starts (RED cron) |
| ISS-005 | removed, resolved in 25c4417 | Low | Resolved | grafana 0.3.0's and prometheus 0.2.1's footprints quote only older versions' figures |
| ISS-004 | [ISS-004_20261114_partners_pg_hba_admits_by_password.md](ISS-004_20261114_partners_pg_hba_admits_by_password.md) | Low | Resolved | partners' database admits by role and password, access model still calls it unverified |
| ISS-003 | [ISS-003_20261114_formats_status_line_stale.md](ISS-003_20261114_formats_status_line_stale.md) | Low | Resolved | formats.md's status line says draft v32, its text is at v33 |
| ISS-002 | [ISS-002_20261114_clinic_load_slow_vault_503.md](ISS-002_20261114_clinic_load_slow_vault_503.md) | Medium | Open | clinic load-data ~28 min; cold storage 503s leave lab's archiver 66 failures before T0 |
| ISS-001 | [ISS-001_20261114_loader_misses_unplanted_seed_faults.md](ISS-001_20261114_loader_misses_unplanted_seed_faults.md) | High | Resolved | loader doesn't check seed-file faults' lines are in the scenario's copies (s2, s7, s8 went unplanted) |
