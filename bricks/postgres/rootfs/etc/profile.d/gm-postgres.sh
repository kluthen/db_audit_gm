# db_audit_gm PostgreSQL node: PostgreSQL server tools on the PATH, those of
# the node's engine (the image's PG_MAJOR, as s6-overlay keeps the
# container's environment).
gm_pg_major=$(cat /run/s6/container_environment/PG_MAJOR 2>/dev/null) || gm_pg_major=
case $gm_pg_major in
    ''|*[!0-9]*) PATH="$PATH:/usr/local/sbin" ;;
    *) PATH="$PATH:/usr/local/sbin:/usr/lib/postgresql/$gm_pg_major/bin" ;;
esac
unset gm_pg_major
export PATH
