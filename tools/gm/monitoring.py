"""Does each monitoring tool have data from the databases it watches, at the
hand-over check (v1.4.1 master spec 7; capture W2 §4).

A tool can report a database up and collect nothing. So the tool is asked,
on its own node, for data about each database its seed file names
(`model.monitor_sources`): none fails the hand-over, unless the answer key's
`blind_monitoring` declares it blind there, and then data fails it. The
players' validators are not concerned.

One POSIX script a node, run as root through `execnode.exec_node`: a Perl
loop that reads until every source is settled or the way's limit is passed.
`WAYS`, keyed by brick id, holds what differs from tool to tool: what is
read, how often, for how long, and the Perl `judge` of one reading. No
metric's value is kept: a record holds one name seen, or the reason.
"""

from dataclasses import dataclass, field

from . import model
from .execnode import exec_node
from .model import GmError

MARGIN = 60     # seconds exec_node waits beyond the loop's limit

# `judge(name, page)` returns (the name of a data sample or undef, whether a
# source declared blind is settled by this reading, what was seen instead,
# that reason's rank). Readings add up: the highest rank's latest reason
# stays. `page` is undef when nothing answered.
_EXPORTER = r"""
sub judge {
    my ($name, $page) = @_;
    return (undef, 0, 'its page does not answer', 0) unless defined $page;
    my $why = 'no pg_ series';
    for my $line (split /\n/, $page) {
        next unless $line =~ /^(pg_[A-Za-z0-9_:]*)(?:\{.*\})?\s+(\S+)/;
        my ($series, $value) = ($1, $2);
        if ($series eq 'pg_up') { $why = "only pg_up $value"; next }
        next if $series =~ /^pg_(?:exporter_|scrape_collector_)/;
        return ($series);
    }
    return (undef, 1, $why, 1);
}
"""

_PGWATCH = r"""
sub judge {
    my ($name, $page) = @_;
    return (undef, 0, 'its page does not answer', 0) unless defined $page;
    (my $value = $name) =~ s/([\\"])/\\$1/g;
    my $label = qr/[{,]\Qdbname="$value"\E[,}]/;
    my $oldest = (time - 600) * 1000;
    my ($why, $rank) = ('no series about it', 1);
    for my $line (split /\n/, $page) {
        next unless $line =~ /^(pgwatch_[A-Za-z0-9_:]*)(\{.*\})\s+(\S+)(?:\s+(-?\d+))?\s*$/;
        my ($series, $labels, $sample, $stamp) = ($1, $2, $3, $4);
        next unless $labels =~ $label;
        if ($series eq 'pgwatch_instance_up') {
            ($why, $rank) = ("only pgwatch_instance_up $sample", 3);
        } elsif (defined $stamp && $stamp < $oldest) {
            ($why, $rank) = ('only series older than ten minutes', 2) if $rank < 3;
        } else {
            return ($series);
        }
    }
    return (undef, 0, $why, $rank);
}
"""

_HEALTH = r"""
use JSON::PP ();
sub judge {
    my ($name, $page) = @_;
    return (undef, 0, 'no results file', 0) unless defined $page;
    my $results = eval { JSON::PP->new->utf8->decode($page) };
    return (undef, 0, 'its results file does not parse', 0)
        unless ref $results eq 'HASH' && ref $results->{items} eq 'ARRAY';
    my @t = gmtime(time - 600);
    my $cutoff = sprintf('%04d-%02d-%02dT%02d:%02d:%02dZ',
                         $t[5] + 1900, $t[4] + 1, @t[3, 2, 1, 0]);
    my $at = $results->{at} // '';
    return (undef, 0, "results older than ten minutes (at $at)", 1) if $at lt $cutoff;
    my @items = grep { ($_->{instance} // '') eq $name } @{$results->{items}};
    return (undef, 0, 'no item about it in the results', 1) unless @items;
    for my $item (@items) {
        my $check = $item->{check} // '';
        next if $check eq 'connection' || $check eq 'hot_standby_delay';
        return ($check) unless ($item->{state} // 'UNKNOWN') eq 'UNKNOWN';
    }
    return (undef, 1, 'nothing but connection, hot_standby_delay and UNKNOWN states', 1);
}
"""

# The loop: one `GM <n> data|none <seen>` line for each line of GM_SOURCES
# (`<blind 0|1> TAB <name>`), as each is settled.
_LOOP = r"""
use strict;
use warnings;
$| = 1;
my ($read, $every, $limit) = @ENV{qw(GM_READ GM_EVERY GM_LIMIT)};
my @sources = map { [split /\t/, $_, 2] } split /\n/, $ENV{GM_SOURCES};
%JUDGE%
sub page {
    my $fh;
    if ($read =~ m{^http://}) {
        open($fh, '-|', 'curl', '-fsS', '-m', '10', $read) or die "curl: $!\n";
    } else {
        open($fh, '<', $read) or return undef;
    }
    local $/;
    my $text = <$fh> // '';
    return close($fh) ? $text : undef;
}

my %open = map { $_ => [-1, ''] } 0 .. $#sources;
my $start = time;
while (1) {
    my $page = page();
    for my $i (sort { $a <=> $b } keys %open) {
        my ($blind, $name) = @{$sources[$i]};
        my ($data, $settles, $why, $rank) = judge($name, $page);
        if (defined $data) {
            print "GM $i data $data\n";
            delete $open{$i};
            next;
        }
        $open{$i} = [$rank, $why] if $rank >= $open{$i}[0];
        if ($blind && $settles) {
            print "GM $i none $why\n";
            delete $open{$i};
        }
    }
    last if !%open || time - $start >= $limit;
    select(undef, undef, undef, $every);
}
print "GM $_ none $open{$_}[1], in $limit s\n" for sort { $a <=> $b } keys %open;
"""


@dataclass(frozen=True)
class Way:
    """How one monitoring brick is asked."""
    read: str       # the page's URL, or the results file
    every: float    # seconds between two readings
    limit: int      # seconds after which a source with no data is given up
    judge: str      # Perl

    def script(self):
        return "exec perl - <<'GM_PERL'\n" + _LOOP.replace("%JUDGE%", self.judge) + "GM_PERL\n"

    def env(self, sources):
        """`sources`: [(name, declared blind)]."""
        return {"GM_READ": self.read, "GM_EVERY": str(self.every), "GM_LIMIT": str(self.limit),
                "GM_SOURCES": "\n".join(f"{int(blind)}\t{name}" for name, blind in sources)}


# `every` and `limit` are one collection interval at most. pgwatch 4.2
# empties its page each time anyone reads it, hence the fast reading.
WAYS = {
    "postgres-exporter": Way("http://127.0.0.1:9187/metrics", 5, 30, _EXPORTER),
    "pgwatch": Way("http://127.0.0.1:9188/metrics", 0.5, 75, _PGWATCH),
    "health-check": Way("/var/lib/health/results/checks.json", 5, 300, _HEALTH),
}


@dataclass
class Monitoring:
    records: list = field(default_factory=list)     # state.yaml's `monitoring`
    lines: list = field(default_factory=list)
    failures: list = field(default_factory=list)


def _ask(way, ldir, node, sources, impl, docker):
    """{index in `sources`: (data, seen)} as the node answered; GmError when
    the script could not run or did not answer for every source."""
    result = exec_node(ldir, node, "root", stdin=way.script(), env=way.env(sources),
                       timeout=way.limit + MARGIN, docker=docker, impl=impl)
    if result.returncode != 0:
        detail = " ".join((result.stderr or "").split())[-200:]
        raise GmError(f"the script ended with status {result.returncode}"
                      + (f": {detail}" if detail else ""))
    answers = {}
    for line in (result.stdout or "").splitlines():
        words = line.split(" ", 3)
        if len(words) == 4 and words[0] == "GM" and words[2] in ("data", "none"):
            answers[int(words[1])] = (words[2] == "data", words[3])
    if any(i not in answers for i in range(len(sources))):
        raise GmError("the script did not answer for every source")
    return answers


def _judge(found, node, brick, label, host, why, data, seen):
    """One source's record, line and failure into `found`; `why`: the answer
    key's reason when it declares the tool blind there, else None; `data`:
    None when the tool could not be asked."""
    blind = why is not None
    about = host if label == host else f"{host} (source {label})"
    failure = None
    if data is None:
        line = f"could not be asked about {about}: {seen}"
        failure = f"{node}: {brick} could not be asked about {about}: {seen}"
    elif data:
        line = f"has data from {about} ({seen})"
        if blind:
            failure = (f"{node}: {brick} has data from {about}, and gm/answer-key.yaml says "
                       "it is blind on purpose")
    elif blind:
        line = f"has no data from {about}, as the answer key says: {why}"
    else:
        line = f"has NO data from {about}: {seen}"
        failure = f"{node}: {brick} collects nothing from {about}: {seen}"
    found.records.append({"node": node, "brick": brick, "database": host, "source": label,
                          "data": data, "seen": seen, "blind": blind,
                          "passed": failure is None})
    found.lines.append(f"{node}: {brick} {line}")
    if failure:
        found.failures.append(failure)


def check(scenario, impl, ldir, docker):
    """Every source of every monitoring node, the nodes one after the other
    in topology order; a Monitoring, empty when no node watches a database."""
    blind = {(e["node"], e["database"]): e["why"]
             for e in scenario.answer_key.get("blind_monitoring", [])}
    found = Monitoring()
    for node in scenario.nodes:
        name = node["name"]
        brick = scenario.bricks[name]
        way = WAYS.get(brick.id)
        sources = model.monitor_sources(node, brick, scenario.dir) if way else []
        if not sources:
            continue
        asked = [(label, (name, host) in blind) for label, host in sources]
        try:
            answers = _ask(way, ldir, name, asked, impl, docker)
        except GmError as exc:
            reason = " ".join(str(exc).split())
            answers = {i: (None, reason) for i in range(len(sources))}
        for i, (label, host) in enumerate(sources):
            _judge(found, name, brick.id, label, host, blind.get((name, host)), *answers[i])
    return found
