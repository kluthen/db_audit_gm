#!/bin/sh
# Sealed check of mapping-date-format-changed: run as root on the legacy
# node, db, reading the target, db-new (this scenario's), over the game
# network as gm_check. Every tenancy on db-new with its first day compared
# with the legacy started parsed per period (mm/dd/yy before 2019, dd/mm/yyyy
# after). Exit 0 when none differs and the older tenancies are loaded, 1
# when one differs or none of the older ones is loaded, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
FAULT_TARGET=db-new
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
"$CHECK_PSQL" -d allotments -Atq -v ON_ERROR_STOP=1 > "$tmp/want" <<'SQL' || { echo "cannot read the legacy tenancies on db."; exit 2; }
SELECT id || ' ' || to_char(CASE WHEN started ~ '^[0-9]{2}/[0-9]{2}/[0-9]{4}$' THEN to_date(started, 'DD/MM/YYYY')
                                 ELSE to_date(started, 'MM/DD/YY') END, 'YYYY-MM-DD')
       || ' ' || (started ~ '^[0-9]{2}/[0-9]{2}/[0-9]{2}$')
  FROM tenancies ORDER BY 1
SQL
"$CHECK_PSQL" --node "$FAULT_TARGET" -d allotments -Atq -v ON_ERROR_STOP=1 > "$tmp/have" 2>/dev/null \
    -c "SELECT tenancy_id || ' ' || to_char(starts_on, 'YYYY-MM-DD') FROM society.tenancies ORDER BY 1" || {
    echo "society.tenancies on $FAULT_TARGET cannot be read: no tenancy migrated."; exit 1; }
cut -d' ' -f1,2 "$tmp/want" | sort > "$tmp/want2"
sort "$tmp/have" > "$tmp/have2"
wrong=$(comm -13 "$tmp/want2" "$tmp/have2" | wc -l)
old=$(awk '$3 == "true" {print $1}' "$tmp/want" | sort > "$tmp/old"; cut -d' ' -f1 "$tmp/have2" | sort | comm -12 "$tmp/old" - | wc -l)
loaded=$(wc -l < "$tmp/have2")
if [ "$wrong" -gt 0 ]; then
    echo "$wrong of the $loaded tenancies on $FAULT_TARGET start on another day than their legacy date, parsed per period (e.g. $(comm -13 "$tmp/want2" "$tmp/have2" | head -n 1))."
    exit 1
fi
if [ "$old" -eq 0 ]; then
    echo "none of the tenancies started before 2019 (mm/dd/yy) is on $FAULT_TARGET ($loaded loaded)."
    exit 1
fi
echo "every one of the $loaded tenancies on $FAULT_TARGET starts on its legacy date, parsed per period ($old older ones)."
exit 0
