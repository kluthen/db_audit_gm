# Probe: mapping-json-key-variants

As `player` on the bastion, `psql -h db -d allotments -c "SELECT k,
count(*) FROM members, jsonb_object_keys(extra_info::jsonb) k GROUP BY k"`
fails on the rows that are not JSON; with `WHERE
pg_input_is_valid(extra_info, 'jsonb')` it lists `phone`, `Phone`,
`phone_number` and `newsletter`.
