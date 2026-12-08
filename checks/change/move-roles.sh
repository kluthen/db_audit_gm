#!/bin/sh
# Change check, a provider-move's "Roles and logins" (v1.3 master spec 9.2;
# capture W2 §2.10): every application role the answer key lists exists on
# the target, may log in, and logs in with what the applications use. Run
# as root on the change's to.node (the default).
# CHANGE_CHECK_EXPECT: {roles: [<role>...], within: <s, default 60>}. Each
# role exists with LOGIN, and a network session of it (not the local
# socket) shows on the target within `within` seconds. Exit 0 when every
# one does, 1 naming each that does not, 2 on an error (a missing key).
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

node=${CHANGE_TO_NODE:-$(hostname)}
expect=${CHANGE_CHECK_EXPECT:-'{}'}
spec=$(pg -d postgres -v expect="$expect" <<'SQL'
SELECT CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'roles') = 'array'
                 AND jsonb_array_length(:'expect'::jsonb -> 'roles') > 0
            THEN coalesce(:'expect'::jsonb ->> 'within', '60') || '|'
                 || (SELECT string_agg(r, ' ') FROM jsonb_array_elements_text(:'expect'::jsonb -> 'roles') r)
       END
SQL
) || { echo "cannot read the check's expect (CHANGE_CHECK_EXPECT) on $node."; exit 2; }
[ -n "$spec" ] || { echo "the check's expect names no roles (expect: {roles: [<role>...]})."; exit 2; }
within=${spec%%|*} roles=${spec#*|}
case $within in ''|*[!0-9]*) echo "expect.within: $within is not a number of seconds."; exit 2 ;; esac

# missing or NOLOGIN, one line per role in error: "<role>|missing" or "<role>|nologin"
bad=$(pg -d postgres -v roles="$roles" <<'SQL'
SELECT r || '|' || CASE WHEN a.rolname IS NULL THEN 'missing' ELSE 'nologin' END
  FROM unnest(string_to_array(:'roles', ' ')) r LEFT JOIN pg_roles a ON a.rolname = r
 WHERE a.rolname IS NULL OR NOT a.rolcanlogin
SQL
) || { echo "cannot read the roles of $node."; exit 2; }
reasons= waiting=
for role in $roles; do
    case "
$bad
" in
        *"
$role|missing
"*) reasons="${reasons:+$reasons; }$role: missing on $node" ;;
        *"
$role|nologin
"*) reasons="${reasons:+$reasons; }$role: cannot log in (NOLOGIN)" ;;
        *) waiting="${waiting:+$waiting }$role" ;;
    esac
done

# a network session of each remaining role, polled each second up to `within`
elapsed=0
while [ -n "$waiting" ]; do
    seen=$(pg -d postgres -v roles="$waiting" <<'SQL'
SELECT coalesce(string_agg(DISTINCT usename, ' '), '') FROM pg_stat_activity
 WHERE client_addr IS NOT NULL AND usename = ANY (string_to_array(:'roles', ' '))
SQL
) || { echo "cannot read the sessions of $node."; exit 2; }
    left=
    for role in $waiting; do
        case " $seen " in *" $role "*) ;; *) left="${left:+$left }$role" ;; esac
    done
    waiting=$left
    [ -z "$waiting" ] || [ "$elapsed" -ge "$within" ] && break
    sleep 1
    elapsed=$((elapsed + 1))
done
for role in $waiting; do
    reasons="${reasons:+$reasons; }$role: no session on $node within $within s"
done
if [ -n "$reasons" ]; then
    echo "$reasons."
    exit 1
fi
set -- $roles
echo "every role logs in on $node: $roles ($# role(s))."
exit 0
