#!/bin/sh
# Sealed check of managed-pending-reboot (v1.1 master spec 10.3, 10.5). Run
# as root on the managed-db server's node. Exit 0 once FAULT_SETTING is no
# longer pending a reboot and its pending value FAULT_VALUE is the one in
# effect (for shared_preload_libraries, every library named loaded); 1
# while it is pending, or no longer pending but not in effect (taken out of
# the parameter set again); 2 on an error.
#
# Through pg_settings, as the GM check role (check-psql): the value in
# effect, whichever way the reboot came (the console, the CLI, the GM).
set -u

CHECK_PSQL=/usr/local/lib/gm/check-psql
[ -n "${FAULT_SETTING:-}" ] && [ -n "${FAULT_VALUE:-}" ] \
    || { echo "FAULT_SETTING and FAULT_VALUE must both be set."; exit 2; }
[ -x "$CHECK_PSQL" ] || { echo "no $CHECK_PSQL on this node: not a postgres 0.6.0 server."; exit 2; }
pg() {
    "$CHECK_PSQL" -d postgres -Atq -v ON_ERROR_STOP=1 -v setting="$FAULT_SETTING" \
        -v value="$FAULT_VALUE" "$@"
}

# pending_restart | the value in effect | the libraries named but not loaded
# (shared_preload_libraries only, else empty) | the value matches
row=$(pg <<'SQL'
SELECT s.pending_restart,
       current_setting(s.name),
       CASE WHEN s.name = 'shared_preload_libraries' THEN
         coalesce((SELECT string_agg(w.lib, ', ' ORDER BY w.lib)
                     FROM (SELECT btrim(x, ' "') AS lib
                             FROM unnest(string_to_array(:'value', ',')) AS x
                           EXCEPT
                           SELECT btrim(l, ' "')
                             FROM unnest(string_to_array(current_setting(s.name), ',')) AS l) AS w
                    WHERE w.lib <> ''), '')
       ELSE '' END,
       CASE WHEN s.name = 'shared_preload_libraries' THEN true
            ELSE lower(replace(current_setting(s.name), ' ', ''))
                 = lower(replace(btrim(:'value', ' '''), ' ', '')) END
  FROM pg_catalog.pg_settings AS s
 WHERE s.name = :'setting'
SQL
) || { echo "cannot query PostgreSQL as the GM check role."; exit 2; }

[ -n "$row" ] || { echo "$FAULT_SETTING is not a setting of this server."; exit 2; }
pending=$(printf '%s' "$row" | cut -d'|' -f1)
current=$(printf '%s' "$row" | cut -d'|' -f2)
missing=$(printf '%s' "$row" | cut -d'|' -f3)
matches=$(printf '%s' "$row" | cut -d'|' -f4)

case $pending in
    t)
        echo "$FAULT_SETTING is still pending a reboot: the parameter set says '$FAULT_VALUE', the server runs '$current'."
        exit 1 ;;
    f) ;;
    *)
        echo "unexpected answer from PostgreSQL: $row"
        exit 2 ;;
esac
if [ -n "$missing" ]; then
    echo "$FAULT_SETTING is no longer pending, but $missing is not loaded (in effect: '$current'): the setting was taken out of the parameter set, not applied."
    exit 1
fi
if [ "$matches" != t ]; then
    echo "$FAULT_SETTING is no longer pending, but runs '$current', not '$FAULT_VALUE': the setting was changed back, not applied."
    exit 1
fi
echo "$FAULT_SETTING is applied: the server was rebooted and runs '$current'."
exit 0
