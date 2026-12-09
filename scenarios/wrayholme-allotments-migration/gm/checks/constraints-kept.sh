#!/bin/sh
# Change check of wrayholme-allotments-migration (master spec 8.3, "the
# target's constraints must still be there"): run as root on the change's
# to.node, db-new. Every constraint target-schema.sql installs on
# society.members, plots, tenancies and payments is there and validated,
# whatever its name: the primary keys, the unique (site, plot_no), the
# check on the tenancies' term, the three foreign keys, and every NOT NULL
# (a key's columns listed in name order).
# Exit 0 when all are, 1 when one is missing or NOT VALID, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}
out=$(pg -d allotments <<'SQL'
WITH want(tbl, kind, cols, ref) AS (VALUES
    ('members', 'p', 'member_id', NULL), ('plots', 'p', 'plot_id', NULL),
    ('tenancies', 'p', 'tenancy_id', NULL), ('payments', 'p', 'payment_id', NULL),
    ('plots', 'u', 'plot_no,site', NULL), ('tenancies', 'c', 'ends_on,starts_on', NULL),
    ('tenancies', 'f', 'member_id', 'members'), ('tenancies', 'f', 'plot_id', 'plots'),
    ('payments', 'f', 'tenancy_id', 'tenancies'),
    ('members', 'n', 'full_name', NULL),
    ('plots', 'n', 'site', NULL), ('plots', 'n', 'plot_no', NULL),
    ('plots', 'n', 'size_m2', NULL), ('plots', 'n', 'has_water', NULL),
    ('tenancies', 'n', 'member_id', NULL), ('tenancies', 'n', 'plot_id', NULL),
    ('tenancies', 'n', 'starts_on', NULL), ('tenancies', 'n', 'ends_on', NULL),
    ('tenancies', 'n', 'fee_paid', NULL),
    ('payments', 'n', 'tenancy_id', NULL), ('payments', 'n', 'amount', NULL),
    ('payments', 'n', 'paid_on', NULL), ('payments', 'n', 'method', NULL)),
have AS (
    SELECT c.relname AS tbl, k.contype::text AS kind, k.convalidated AS valid,
           (SELECT string_agg(a.attname, ',' ORDER BY a.attname) FROM pg_attribute a
             WHERE a.attrelid = k.conrelid AND a.attnum = ANY (k.conkey)) AS cols,
           (SELECT r.relname FROM pg_class r WHERE r.oid = k.confrelid) AS ref
      FROM pg_constraint k JOIN pg_class c ON c.oid = k.conrelid
     WHERE c.relnamespace = 'society'::regnamespace
    UNION ALL
    SELECT c.relname, 'n', true, a.attname, NULL
      FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
     WHERE c.relnamespace = 'society'::regnamespace AND c.relkind = 'r'
       AND a.attnum > 0 AND NOT a.attisdropped AND a.attnotnull)
SELECT coalesce(string_agg(w.tbl || ' ' || CASE w.kind WHEN 'p' THEN 'primary key' WHEN 'u' THEN 'unique'
           WHEN 'c' THEN 'check' WHEN 'f' THEN 'foreign key' ELSE 'not null' END
           || ' (' || w.cols || ')' || CASE WHEN w.ref IS NOT NULL THEN ' to ' || w.ref ELSE '' END
           || CASE WHEN EXISTS (SELECT 1 FROM have h WHERE h.tbl = w.tbl AND h.kind = w.kind AND h.cols = w.cols
                                 AND h.ref IS NOT DISTINCT FROM w.ref) THEN ' NOT VALID' ELSE ' missing' END,
           '; ' ORDER BY w.tbl, w.kind, w.cols), '')
  FROM want w
 WHERE NOT EXISTS (SELECT 1 FROM have h WHERE h.tbl = w.tbl AND h.kind = w.kind AND h.cols = w.cols
                     AND h.ref IS NOT DISTINCT FROM w.ref AND h.valid)
SQL
) || { echo "cannot read the constraints of society on ${CHANGE_TO_NODE:-this node}."; exit 2; }
if [ -z "$out" ]; then
    echo "every constraint of the target schema is there and validated (23, society)."
    exit 0
fi
echo "the target's constraints are not all there: $out."
exit 1
