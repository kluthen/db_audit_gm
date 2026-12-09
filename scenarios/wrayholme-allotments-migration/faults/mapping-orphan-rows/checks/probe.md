# Probe: mapping-orphan-rows

As `player` on the bastion, `psql -h db -d allotments -c "SELECT count(*)
FROM payments p WHERE NOT EXISTS (SELECT 1 FROM tenancies t WHERE t.id =
p.tenancy_id)"` returns 48.
