# Probe: mapping-date-format-changed

As `player` on the bastion, `psql -h db -d allotments -c "SELECT
length(started), min(id), max(id), count(*) FROM tenancies GROUP BY 1"`
shows two lengths, 8 on the older ids and 10 on the later ones; `SELECT
to_date('02/19/12', 'DD/MM/YYYY')` fails, `SELECT to_date('03/04/17',
'DD/MM/YYYY')` returns a date in the year 17.
