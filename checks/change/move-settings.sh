#!/bin/sh
# Change check, a provider-move's "Settings carried" (v1.3 master spec 9.2;
# capture W2 §2.10): each tuned setting the answer key lists has its value
# on the target, from the parameter set into managed, from a configuration
# file out of it. Run as root on the change's to.node (the default).
# CHANGE_CHECK_EXPECT: {settings: {<name>: <value>}}. Each value in force
# equals the expected one, compared in the setting's base unit (4GB and
# 524288 of 8kB are one value; 5min and 300 of s too), booleans and enums
# as PostgreSQL reads them; its pg_settings.sourcefile is the provider's
# include (/etc/fogbank/params.conf) into managed (CHANGE_DIRECTION into),
# its source a configuration file out of it. A setting pending a restart
# fails. Exit 0 when every one holds, 1 naming each that does not, 2 on an
# error (a missing key, an unknown setting, a value that cannot be read).
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
INCLUDE=/etc/fogbank/params.conf
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

node=${CHANGE_TO_NODE:-$(hostname)}
direction=${CHANGE_DIRECTION:-}
expect=${CHANGE_CHECK_EXPECT:-'{}'}
case $direction in
    into|out) ;;
    *) echo "CHANGE_DIRECTION is '$direction', not into or out: a provider-move's check."; exit 2 ;;
esac
out=$(pg -d postgres -v expect="$expect" -v direction="$direction" \
        -v include="$INCLUDE" -v node="$node" <<'SQL'
WITH want AS (
    SELECT key AS name, CASE jsonb_typeof(value) WHEN 'string' THEN value #>> '{}'
                                                 ELSE value::text END AS want
      FROM jsonb_each(CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'settings') = 'object'
                           THEN :'expect'::jsonb -> 'settings' ELSE '{}' END)),
joined AS (
    SELECT w.name, btrim(w.want, ' ''"') AS want, s.setting, s.unit, s.vartype, s.source,
           s.sourcefile, s.pending_restart, current_setting(w.name, true) AS shown,
           regexp_match(btrim(w.want, ' ''"'), '^\s*(-?[0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]*)\s*$') AS parts
      FROM want w LEFT JOIN pg_settings s ON s.name = lower(w.name)),
compared AS (
    SELECT j.*, CASE
        WHEN vartype IS NULL THEN NULL
        WHEN vartype = 'bool' THEN
            (lower(want) IN ('on', 'true', 'yes', '1', 't', 'y', 'tr', 'ye'))
            = (setting = 'on')
        WHEN vartype IN ('integer', 'real') AND unit IN ('ms', 's', 'min') THEN
            parts[1]::numeric * CASE coalesce(nullif(parts[2], ''), unit)
                WHEN 'us' THEN 0.001 WHEN 'ms' THEN 1 WHEN 's' THEN 1000 WHEN 'min' THEN 60000
                WHEN 'h' THEN 3600000 WHEN 'd' THEN 86400000 END
            = setting::numeric * CASE unit WHEN 'ms' THEN 1 WHEN 's' THEN 1000 ELSE 60000 END
        WHEN vartype IN ('integer', 'real') AND unit IS NOT NULL THEN
            CASE WHEN coalesce(parts[2], '') = '' THEN parts[1]::numeric * pg_size_bytes(
                         CASE WHEN unit ~ '^[0-9]' THEN unit ELSE '1' || unit END)
                 ELSE pg_size_bytes(want) END
            = setting::numeric * pg_size_bytes(CASE WHEN unit ~ '^[0-9]' THEN unit ELSE '1' || unit END)
        WHEN vartype IN ('integer', 'real') THEN parts[1]::numeric = setting::numeric
        WHEN vartype = 'enum' THEN lower(want) = lower(setting)
        ELSE want = setting END AS same
      FROM joined j)
SELECT CASE
         WHEN vartype IS NULL THEN 'unknown|' || name
         WHEN same IS NULL THEN 'unreadable|' || name || ': ' || want
         WHEN pending_restart THEN 'bad|' || name || ': pending a restart'
         WHEN NOT same THEN 'bad|' || name || ': ' || shown || ' on ' || :'node' || ', expected ' || want
         WHEN :'direction' = 'into' AND sourcefile IS DISTINCT FROM :'include'
              THEN 'bad|' || name || ': not from the parameter set'
         WHEN :'direction' = 'out' AND source <> 'configuration file'
              THEN 'bad|' || name || ': not from a configuration file'
         ELSE 'ok|' || name END
  FROM compared ORDER BY name
SQL
) 2>&1 || { echo "cannot read the settings of $node: $(printf '%s\n' "$out" | head -n 1)"; exit 2; }
[ -n "$out" ] || { echo "the check's expect names no settings (expect: {settings: {<name>: <value>}})."; exit 2; }
bad= errors= checked=0 nl='
'
IFS=$nl
for line in $out; do
    checked=$((checked + 1))
    case $line in
        unknown\|*) errors="${errors:+$errors; }${line#*|}: not a setting of this server" ;;
        unreadable\|*) errors="${errors:+$errors; }${line#*|}: not a value of the setting's kind" ;;
        bad\|*) bad="${bad:+$bad; }${line#*|}" ;;
    esac
done
unset IFS
if [ -n "$errors" ]; then
    echo "$errors."
    exit 2
fi
if [ -n "$bad" ]; then
    echo "$bad."
    exit 1
fi
echo "every setting carried on $node ($checked setting(s), from $([ "$direction" = into ] && echo "the parameter set" || echo "the configuration"))."
exit 0
