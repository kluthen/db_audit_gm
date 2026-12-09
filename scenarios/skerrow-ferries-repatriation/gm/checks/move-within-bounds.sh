#!/bin/sh
# Change check, a provider-move's "Within bounds" out of managed (v1.3 master
# spec 9.2 and 6.4; access model 11; capture W2 §2.10): the players used no
# physical replication command against the managed source, and did not
# quiet its log while the switch was on. Its entry sets `on:` to the
# change's from.node, where it runs as root; it refuses (exit 2) to run
# anywhere else, or on a move into managed. No expect.
# - The source's log files (log_directory, every file but .csv and .json)
#   hold no `received replication command:` line for BASE_BACKUP,
#   START_REPLICATION or CREATE_REPLICATION_SLOT physical (without
#   LOGICAL), timed after CHANGE_HANDOVER_AT, by a user other than postgres;
#   a line whose prefix shows its client counts only off the local socket.
#   Each line is read against the prefixes of CHANGE_LOG_PREFIXES (%m and %t
#   a time with its zone, %u the user, %h and %r the client, any other
#   escape anything; the server's own when the list is empty); the times are
#   compared as instants by PostgreSQL.
# - CHANGE_SET_BREACHES is empty (the parameter set held no
#   log_min_messages above log while the switch was on).
# - When CHANGE_SWITCH_SPANS is not empty, pg_db_role_setting holds no
#   log_min_messages above log.
# Exit 0 within bounds, 1 out of bounds (the first finding's command, user
# and time, and the count), 2 on an error, or when a physical command's
# line matches no prefix in force and nothing else is found.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

from=${CHANGE_FROM_NODE:-} here=$(hostname)
[ -n "$from" ] || { echo "CHANGE_FROM_NODE is empty: no source to judge."; exit 2; }
if [ "$here" != "$from" ]; then
    echo "runs on $here, not the source $from: its entry needs on: $from."
    exit 2
fi
[ "${CHANGE_DIRECTION:-}" = out ] || {
    echo "CHANGE_DIRECTION is '${CHANGE_DIRECTION:-}': within bounds judges a move out of managed only."
    exit 2; }
handover=${CHANGE_HANDOVER_AT:-}
[ -n "$handover" ] || { echo "CHANGE_HANDOVER_AT is empty: the game's first hand-over is unknown."; exit 2; }
nl='
'

settings=$(pg -d postgres <<'SQL'
SELECT CASE WHEN current_setting('log_directory') LIKE '/%' THEN current_setting('log_directory')
            ELSE current_setting('data_directory') || '/' || current_setting('log_directory') END;
SELECT current_setting('log_line_prefix');
SQL
) || { echo "cannot read the log settings of $from."; exit 2; }
logdir=${settings%%"$nl"*}
MOVE_PREFIXES=${CHANGE_LOG_PREFIXES:-${settings#*"$nl"}}
export MOVE_PREFIXES
[ -d "$logdir" ] || { echo "the log directory $logdir of $from is missing."; exit 2; }

# One line per physical command of a role other than postgres off the local
# socket: <time>\t<user>\t<command>; `?\t<line>` for one no prefix reads;
# last, `#\t<lines read>\t<files>`.
found=$(perl -e '
use strict; use warnings;
my $dir = shift;
my @res;
for my $prefix (split /\n/, $ENV{MOVE_PREFIXES}) {
    my ($re, $n, %slot) = ("", 0);
    my @parts = split /(%-?[0-9]*[A-Za-z%])/, $prefix;
    for my $p (@parts) {
        if ($p =~ /^%(-?)([0-9]*)([A-Za-z%])$/) {
            my ($pad, $c) = ($2 ne "", $3);
            my $sp = $pad ? q{\s*} : "";
            if ($c eq "%") { $re .= q{%}; next; }
            if ($c eq "m") { $re .= q{(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+ \S+)}; $slot{t} //= ++$n; next; }
            if ($c eq "t") { $re .= q{(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \S+)}; $slot{t} //= ++$n; next; }
            if ($c eq "u") { $re .= "$sp(.*?)$sp"; $slot{u} //= ++$n; next; }
            if ($c eq "h" or $c eq "r") { $re .= "$sp(.*?)$sp"; $slot{h} //= ++$n; next; }
            $re .= q{.*?};
        } else {
            $re .= quotemeta $p;
        }
    }
    next unless $slot{t} and $slot{u};
    push @res, [qr/^$re[A-Z0-9]+:\s+received replication command: (.*)$/, \%slot, $n + 1];
}
my ($lines, $files) = (0, 0);
opendir my $dh, $dir or die "cannot open $dir: $!\n";
for my $f (sort grep { !/\.(csv|json)$/ && -f "$dir/$_" } readdir $dh) {
    open my $fh, "<", "$dir/$f" or die "cannot read $dir/$f: $!\n";
    $files++;
    while (my $line = <$fh>) {
        $lines++;
        next unless $line =~ /received replication command: \s*(BASE_BACKUP|START_REPLICATION|CREATE_REPLICATION_SLOT)\b(.*)/;
        my ($word, $rest) = ($1, $2);
        next if $word ne "BASE_BACKUP" and $rest =~ /\bLOGICAL\b/;
        chomp $line;
        my $read = 0;
        for my $r (@res) {
            my @g = $line =~ $r->[0] or next;
            my %s = %{$r->[1]};
            my ($t, $u) = ($g[$s{t} - 1], $g[$s{u} - 1]);
            my $h = $s{h} ? $g[$s{h} - 1] : "";
            $read = 1;
            last if $u eq "postgres" or $h =~ /^\[local\]/;
            print "$t\t$u\t$word\n";
            last;
        }
        (my $shown = $line) =~ s/\t/ /g;
        print "?\t$shown\n" unless $read;
    }
}
print "#\t$lines\t$files\n";
' "$logdir" 2>&1) || { echo "cannot read the log of $from: ${found%%"$nl"*}"; exit 2; }

summary=${found##*"$nl"}
case $summary in "#	"*) ;; *) summary=$found ;; esac
read_lines=$(printf '%s' "$summary" | cut -f 2) read_files=$(printf '%s' "$summary" | cut -f 3)
unread= unread_count=0 rows=
IFS=$nl
for row in $found; do
    case $row in
        "#	"*) ;;
        "?	"*) unread_count=$((unread_count + 1)); [ -n "$unread" ] || unread=${row#??} ;;
        *) rows="$rows$row$nl" ;;
    esac
done
unset IFS

findings=
if [ -n "$rows" ]; then
    commands=$(pg -d postgres -v rows="$rows" -v handover="$handover" <<'SQL'
WITH c AS (SELECT a[1]::timestamptz AS at, a[2] AS who, a[3] AS what
             FROM regexp_split_to_table(rtrim(:'rows', E'\n'), E'\n') r,
                  LATERAL string_to_array(r, E'\t') a),
after AS (SELECT * FROM c WHERE at > :'handover'::timestamptz)
SELECT 'out of bounds: ' || what || ' by ' || who || ' at '
       || to_char(at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')
       || ' (' || (SELECT count(*) FROM after) || ' found)'
  FROM after ORDER BY at LIMIT 1
SQL
) 2>&1 || { echo "cannot compare the log's times on $from: ${commands%%"$nl"*}"; exit 2; }
    findings=$commands
fi

if [ -n "${CHANGE_SET_BREACHES:-}" ]; then
    first=${CHANGE_SET_BREACHES%%;*}
    count=1 rest=$CHANGE_SET_BREACHES
    while [ "$rest" != "${rest#*;}" ]; do rest=${rest#*;}; count=$((count + 1)); done
    findings="${findings:+$findings; }out of bounds: log_min_messages ${first#* } in the parameter set at ${first%% *} while the switch was on ($count found)"
fi

if [ -n "${CHANGE_SWITCH_SPANS:-}" ]; then
    quiet=$(pg -d postgres <<'SQL'
WITH s AS (
    SELECT coalesce(r.rolname, 'every role') AS who, coalesce(d.datname, 'every database') AS db,
           substr(c, length('log_min_messages=') + 1) AS value
      FROM pg_db_role_setting x
      LEFT JOIN pg_roles r ON r.oid = x.setrole LEFT JOIN pg_database d ON d.oid = x.setdatabase,
      unnest(x.setconfig) c
     WHERE lower(c) LIKE 'log_min_messages=%'),
above AS (
    SELECT * FROM s WHERE EXISTS (
        SELECT 1 FROM unnest(string_to_array(lower(btrim(value, ' ''"')), ',')) e
         WHERE array_position(ARRAY['debug5', 'debug4', 'debug3', 'debug2', 'debug1', 'info',
                                    'notice', 'warning', 'error', 'log', 'fatal', 'panic'],
                              btrim(regexp_replace(e, '^.*:', ''))) > 10))
SELECT 'out of bounds: log_min_messages ' || value || ' for ' || who || ' in ' || db
       || ' (pg_db_role_setting, ' || (SELECT count(*) FROM above) || ' found)'
  FROM above ORDER BY who, db LIMIT 1
SQL
) || { echo "cannot read pg_db_role_setting on $from."; exit 2; }
    [ -n "$quiet" ] && findings="${findings:+$findings; }$quiet"
fi

if [ -n "$findings" ]; then
    [ "$unread_count" -gt 0 ] && findings="$findings; $unread_count physical command line(s) matched no log_line_prefix in force"
    echo "$findings."
    exit 1
fi
if [ "$unread_count" -gt 0 ]; then
    echo "$unread_count physical command line(s) on $from match no log_line_prefix in force: the GM judges from the log: $unread"
    exit 2
fi
echo "within bounds on $from: no physical replication command after $handover by a role other than postgres ($read_lines line(s) read in $read_files file(s)), no quieted log."
exit 0
