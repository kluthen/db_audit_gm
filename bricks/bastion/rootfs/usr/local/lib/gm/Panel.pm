# Panel.pm (DO NOT TAMPER): what the control panel's renderer (render-panel,
# root) and the `panel` CLI (player) share: reading the panel's state file
# and putting it into words (v1.2 master spec 6.6; capture W2 §9 of
# specs/versions/v1.2/panel-interfaces.md). The state file holds nothing
# the players may not see (W2 §9.1); this module only reads it.
package Panel;

use strict;
use warnings;
use JSON::PP ();
use Exporter qw(import);

our @EXPORT_OK = qw(
    state_path load_state has_panel valid_name team_named button_named gtime hhmm
    choice_text origin_words status_words history_newest
);

# The state file (W2 §9.1). GM_PANEL_STATE points elsewhere for a test run
# off the bastion; on the bastion it is never set.
sub state_path { return $ENV{GM_PANEL_STATE} || '/run/panel/state.json' }

# Button and team ids, choice names (W2 §8.2).
sub valid_name { my ($n) = @_; return defined $n && !ref $n && $n =~ /\A[a-z0-9._-]{1,63}\z/ }

# load_state [path]: the state as a hash, its lists always lists; dies with
# a one-line reason when the file is missing, is not JSON, or is not a
# panel state of format 1.
sub load_state {
    my ($path) = @_;
    $path //= state_path();
    open my $fh, '<:raw', $path or die "no panel state ($path: $!)\n";
    my $text = do { local $/; <$fh> };
    close $fh;
    my $state = eval { JSON::PP->new->utf8->decode($text) };
    die "$path is not JSON\n" unless ref $state eq 'HASH';
    die "$path is not a panel state file\n"
        unless ($state->{kind} // '') eq 'panel' && ($state->{format} // 0) == 1;
    for my $key (qw(teams buttons running history handouts)) {
        $state->{$key} = [grep { ref $_ eq 'HASH' } @{ ref $state->{$key} eq 'ARRAY' ? $state->{$key} : [] }];
    }
    return $state;
}

# has_panel <state>: the scenario declares a panel (W2 §9.2 `panel`).
sub has_panel { my ($state) = @_; return $state && $state->{panel} ? 1 : 0 }

sub team_named {
    my ($state, $id) = @_;
    return unless defined $id;
    for my $t (@{ $state->{teams} }) { return $t if ($t->{id} // '') eq $id }
    return;
}

sub button_named {
    my ($state, $id) = @_;
    return unless defined $id;
    for my $b (@{ $state->{buttons} }) { return $b if ($b->{id} // '') eq $id }
    return;
}

# gtime <game time>: "2026-12-02 14:02", the customer's own clock.
sub gtime {
    my ($t) = @_;
    return "\x{2014}" unless defined $t && !ref $t;
    return "$1 $2" if $t =~ /\A(\d{4}-\d\d-\d\d)T(\d\d:\d\d)/;
    return $t;
}

# hhmm <game time>: "14:02".
sub hhmm {
    my ($t) = @_;
    return "\x{2014}" unless defined $t && !ref $t;
    return $1 if $t =~ /\A\d{4}-\d\d-\d\dT(\d\d:\d\d)/;
    return $t;
}

# choice_text <choice object>: the values chosen, "2026-11"; '' for none.
sub choice_text {
    my ($c) = @_;
    return '' unless ref $c eq 'HASH';
    return join ', ', map { defined $c->{$_} && !ref $c->{$_} ? $c->{$_} : '' } sort keys %$c;
}

# origin_words <origin>: where a press came from, as the players know it.
sub origin_words {
    my ($o) = @_;
    return 'the page' if ($o // '') eq 'console';
    return 'the command' if ($o // '') eq 'cli';
    return "\x{2014}";
}

# status_words <status>: a history entry's status in words.
my %STATUS = (refused => 'refused', running => 'running', done => 'done', failed => 'failed');
sub status_words { my ($s) = @_; return $STATUS{ $s // '' } // "\x{2014}" }

# history_newest <state>: the history, newest first (the file lists it
# oldest first).
sub history_newest { my ($state) = @_; return reverse @{ $state->{history} } }

1;
