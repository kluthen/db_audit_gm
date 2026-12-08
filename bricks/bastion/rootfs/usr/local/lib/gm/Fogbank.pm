# Fogbank.pm (DO NOT TAMPER): what the console's renderer (render-console,
# root) and the `fogbank` CLI (player) share: reading the state file and
# putting its figures into words (v1.1 master spec 8.2, 8.4, 9.4; capture
# W2 §3 to §5, specs/versions/v1.1/fogbank-interfaces.md). The state file
# holds nothing the players may not see (W2 §4.1); this module only reads it.
package Fogbank;

use strict;
use warnings;
use JSON::PP ();
use Exporter qw(import);

our @EXPORT_OK = qw(
    state_path load_state valid_name server_named type_of money signed_money share
    gtime gday gib storage_used seconds memory_size event_detail events_newest
    servers_of_kind replication_words transfer_out_words
);

# The state file (W2 §4.1). GM_FOGBANK_STATE points elsewhere for a test
# run off the bastion; on the bastion it is never set.
sub state_path { return $ENV{GM_FOGBANK_STATE} || '/run/fogbank/state.json' }

# Names of servers, types, settings, extensions, databases and log files
# (W2 §3).
sub valid_name { my ($n) = @_; return defined $n && !ref $n && $n =~ /\A[a-z0-9._-]{1,63}\z/ }

# load_state [path]: the state as a hash; dies with a one-line reason when
# the file is missing, is not JSON, or is not a Fogbank state of format 1.
sub load_state {
    my ($path) = @_;
    $path //= state_path();
    open my $fh, '<:raw', $path or die "no Fogbank state ($path: $!)\n";
    my $text = do { local $/; <$fh> };
    close $fh;
    my $state = eval { JSON::PP->new->utf8->decode($text) };
    die "$path is not JSON\n" unless ref $state eq 'HASH';
    die "$path is not a Fogbank state file\n"
        unless ($state->{kind} // '') eq 'fogbank' && ($state->{format} // 0) == 1;
    for my $key (qw(servers types storage events)) {
        $state->{$key} = [] unless ref $state->{$key} eq 'ARRAY';
    }
    return $state;
}

sub server_named {
    my ($state, $name) = @_;
    for my $s (@{ $state->{servers} }) { return $s if ($s->{name} // '') eq $name }
    return;
}

sub servers_of_kind {
    my ($state, $kind) = @_;
    return grep { ($_->{kind} // '') eq $kind } @{ $state->{servers} };
}

# type_of <state> <name>: the type's entry of the ladder (W2 §4.4), or undef.
sub type_of {
    my ($state, $name) = @_;
    return unless defined $name;
    for my $t (@{ $state->{types} }) { return $t if ($t->{name} // '') eq $name }
    return;
}

# money <number> <currency>: "1 014.00 €"; "—" when unknown.
sub money {
    my ($n, $cur) = @_;
    return "\x{2014}" unless defined $n && !ref $n;
    my $neg = $n < 0;
    my $text = sprintf '%.2f', abs $n;
    1 while $text =~ s/^(\d+)(\d{3})/$1 $2/;
    $text = "-$text" if $neg && $text ne '0.00';
    return defined $cur && $cur ne '' ? "$text $cur" : $text;
}

# signed_money: as money, with a sign either way ("+210.00 €", "-210.00 €").
sub signed_money {
    my ($n, $cur) = @_;
    return money($n, $cur) unless defined $n && !ref $n;
    my $text = money($n, $cur);
    return $n > 0 ? "+$text" : $text;
}

# share <0..1>: "8.1%"; "—" when unknown.
sub share {
    my ($x) = @_;
    return "\x{2014}" unless defined $x && !ref $x;
    return sprintf '%.1f%%', 100 * $x;
}

# gtime <game time>: "2026-11-24 15:02", the customer's own clock (W2 §3).
sub gtime {
    my ($t) = @_;
    return "\x{2014}" unless defined $t && !ref $t;
    return "$1 $2" if $t =~ /\A(\d{4}-\d\d-\d\d)T(\d\d:\d\d)/;
    return $t;
}

sub gday {
    my ($t) = @_;
    return "\x{2014}" unless defined $t && !ref $t;
    return $1 if $t =~ /\A(\d{4}-\d\d-\d\d)/;
    return $t;
}

# gib <number>: "1.4 GiB", "200 GiB".
sub gib {
    my ($x) = @_;
    return "\x{2014}" unless defined $x && !ref $x;
    my $text = sprintf '%.1f', $x;
    $text =~ s/\.0\z//;
    return "$text GiB";
}

# storage_used <server>: "1.4 GiB of 200 GiB (0.7%)", or "not measured yet,
# of 200 GiB".
sub storage_used {
    my ($s) = @_;
    my $st = ref $s->{storage} eq 'HASH' ? $s->{storage} : {};
    my $of = defined $st->{gib} ? gib($st->{gib}) : ($st->{size} // "\x{2014}");
    my $used = $st->{used_gib};
    return "not measured yet, of $of" unless defined $used && !ref $used;
    my $pct = $st->{gib} ? sprintf(' (%.1f%%)', 100 * $used / $st->{gib}) : '';
    return gib($used) . " of $of$pct";
}

# seconds <number>: "0 s", "12.5 s".
sub seconds {
    my ($x) = @_;
    return "\x{2014}" unless defined $x && !ref $x;
    my $text = sprintf '%.1f', $x;
    $text =~ s/\.0\z//;
    return "$text s";
}

# memory_size <MiB>: "1 GiB", "512 MiB".
sub memory_size {
    my ($mib) = @_;
    return "\x{2014}" unless defined $mib && !ref $mib;
    return ($mib / 1024) . ' GiB' if $mib >= 1024 && $mib % 512 == 0;
    return "$mib MiB";
}

# event_detail <event>: what the event says, in a line (W2 §5.1): a
# request's verb and its arguments, an outcome as `<outcome>: <message>`, a
# status as `<status>: <message>`.
sub event_detail {
    my ($e) = @_;
    my $kind = $e->{event} // '';
    my $message = defined $e->{message} && !ref $e->{message} ? $e->{message} : '';
    if ($kind eq 'request') {
        my $args = ref $e->{args} eq 'HASH' ? $e->{args} : {};
        my @words = map { "$_ " . _plain($args->{$_}) } grep { $_ ne 'server' } sort keys %$args;
        my $text = join ' ', ($e->{verb} // 'request'), @words;
        $text .= " (origin $e->{origin})" if defined $e->{origin} && !ref $e->{origin};
        return $text;
    }
    if ($kind eq 'outcome') {
        my $outcome = $e->{outcome} // 'outcome';
        return $message ne '' ? "$outcome: $message" : $outcome;
    }
    if ($kind eq 'status') {
        my $status = $e->{status} // 'status';
        return $message ne '' ? "$status: $message" : $status;
    }
    return $message;
}

# replication_words <server>: a managed server's Replication block (v1.3
# master spec 6.5; capture W2 §2.7, §2.9 of specs/versions/v1.3/
# interfaces.md) in words, for the console and the CLI alike: a hash of
# `switch` ("on", "off", either with " (pending reboot)"), `bounds`
# ([name, value, "(default)" or "(set)"]), `roles` ([role, database,
# destination, "yes" or "no"]) and `slots` ([slot, type, database, "yes"
# or "no", retained WAL in MiB, status]); undef when the state has none.
sub replication_words {
    my ($s) = @_;
    my $m = ref $s->{managed} eq 'HASH' ? $s->{managed} : {};
    my $r = $m->{replication};
    return undef unless ref $r eq 'HASH';
    my $sw = ref $r->{switch} eq 'HASH' ? $r->{switch} : {};
    my $switch = ($sw->{value} // '') eq 'on' ? 'on' : 'off';
    $switch .= ' (pending reboot)' if ($sw->{state} // '') eq 'pending';
    my $list = sub { grep { ref $_ eq 'HASH' } @{ ref $r->{$_[0]} eq 'ARRAY' ? $r->{$_[0]} : [] } };
    my $yes = sub { $_[0] ? 'yes' : 'no' };
    return {
        switch => $switch,
        bounds => [map { [_text($_->{name}), _text($_->{value}),
                          ($_->{source} // '') eq 'set' ? '(set)' : '(default)'] } $list->('bounds')],
        roles  => [map { [_text($_->{role}), _text($_->{database}), _text($_->{destination}),
                          $yes->($_->{in_use})] } $list->('roles')],
        slots  => [map { [_text($_->{slot}), _text($_->{type}), _text($_->{database}),
                          $yes->($_->{active}), wal_mib($_->{retained_bytes}), _text($_->{wal_status})] }
                   $list->('slots')],
    };
}

# wal_mib <bytes>: "12.3 MiB", "0 MiB"; a dash when unknown.
sub wal_mib {
    my ($b) = @_;
    return "\x{2014}" unless defined $b && !ref $b && $b =~ /\A-?[0-9]+(?:\.[0-9]+)?\z/;
    my $text = sprintf '%.1f', $b / 1024 / 1024;
    $text =~ s/\.0\z//;
    return "$text MiB";
}

sub _text { my ($v) = @_; return defined $v && !ref $v && $v ne '' ? $v : "\x{2014}" }

# transfer_out_words <state>: data transfer out's rate (v1.3 master spec 8;
# W2 §2.9), "Data transfer out (leaving Fogbank): 0.08 € a GiB, not
# metered"; undef when the state has no rate.
sub transfer_out_words {
    my ($state) = @_;
    my $t = $state->{transfer_out};
    return undef unless ref $t eq 'HASH' && defined $t->{per_gib} && !ref $t->{per_gib};
    return 'Data transfer out (leaving Fogbank): ' . money($t->{per_gib}, $state->{currency})
        . ' a GiB, not metered';
}

sub _plain {
    my ($v) = @_;
    return 'null' unless defined $v;
    return ref $v ? JSON::PP->new->canonical->encode($v) : $v;
}

# events_newest <state> [server]: the events, newest first (W2 §3: the
# file lists them oldest first), only the server's when one is named.
sub events_newest {
    my ($state, $server) = @_;
    my @events = grep { ref $_ eq 'HASH' } @{ $state->{events} };
    @events = grep { ($_->{server} // '') eq $server } @events if defined $server;
    return reverse @events;
}

1;
