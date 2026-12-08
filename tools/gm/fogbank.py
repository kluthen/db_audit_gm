"""Fogbank Cloud's types, prices, formulas and bill: pure functions.

v1.1 master spec 6.3 (the type ladder), 9.1 (prices, `price_scale`), 7.4
(formulas of the type), 9.2 (accrual), 9.3 (the forecast) and 9.4 (the
budget page's figures). Capture W1 of v1.1: `ladder()`,
`price(type, kind, storage, scale)`, `evaluate(formula, type)` and
`bill(scenario, events, period, now)`, which the loader, `fit`, `render`,
the provider and the console call. Nothing here reads a file or a clock.

Amounts are exact fractions inside and floats rounded half up to the cent
outside: each figure is rounded from its own exact sum, so a total may
differ by a cent from the sum of its rounded lines.
"""

import datetime
import decimal
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple


class FogbankError(ValueError):
    """A type, kind, size, formula, period or event Fogbank refuses."""


# --- The ladder (master spec 6.3) and the price list (9.1) --------------

FAMILIES = {"std": "Standard", "mem": "Memory"}
KINDS = ("vm", "managed-db")
MANAGED_DB_FACTOR = Fraction(7, 4)          # a managed-db is its type's price x 1.75
STORAGE_PER_GIB = Fraction(2, 5)            # standard storage, per GiB allocated a month
TRANSFER_OUT_PER_GIB = Fraction(2, 25)      # data transfer out, per GiB leaving Fogbank; never
                                            # metered (v1.3 master spec 8; W2 §2.9)
HOURS_PER_MONTH = 730                       # prices accrue per hour of a 730-hour month
_MIB = 1024 ** 2
_GIB = 1024 ** 3


@dataclass(frozen=True)
class Type:
    """A type of the ladder: CPU and memory, and its monthly price before
    `price_scale` on a `vm`."""
    name: str                               # <family>.<size>
    family: str                             # std | mem
    size: str                               # s | m | l | xl | 2xl
    cpu: float                              # CPUs
    memory: int                             # bytes
    monthly: int                            # per month, before price_scale

    @property
    def memory_mib(self):
        return self.memory // _MIB

    @property
    def label(self):
        """The console's wording: "Standard, size M: 0.5 vCPU, 512 MiB"."""
        cpu = f"{self.cpu:g}"
        mib = self.memory_mib
        memory = f"{mib // 1024} GiB" if mib >= 1024 and mib % 1024 == 0 else f"{mib} MiB"
        return f"{FAMILIES[self.family]}, size {self.size.upper()}: {cpu} vCPU, {memory}"


def _type(family, size, cpu, memory_mib, monthly):
    return Type(f"{family}.{size}", family, size, cpu, memory_mib * _MIB, monthly)


_LADDER = (
    _type("std", "s", 0.25, 256, 15),
    _type("std", "m", 0.5, 512, 30),
    _type("std", "l", 1, 1024, 60),
    _type("std", "xl", 2, 2048, 120),
    _type("std", "2xl", 4, 4096, 240),
    _type("mem", "s", 0.25, 512, 20),
    _type("mem", "m", 0.5, 1024, 40),
    _type("mem", "l", 1, 2048, 80),
    _type("mem", "xl", 2, 4096, 160),
)


def ladder():
    """The types, name -> Type, in ladder order (a new dict each call)."""
    return {t.name: t for t in _LADDER}


def _lookup(type_):
    if isinstance(type_, Type):
        return type_
    for t in _LADDER:
        if t.name == type_:
            return t
    raise FogbankError(f"{type_!r} is not a type of the ladder "
                       f"({', '.join(t.name for t in _LADDER)})")


def _scale(scale):
    if scale is None:
        return Fraction(1)
    if isinstance(scale, bool) or not isinstance(scale, (int, float, str, Fraction,
                                                         decimal.Decimal)):
        raise FogbankError(f"price_scale {scale!r} is not a number")
    try:
        value = Fraction(str(scale)) if isinstance(scale, float) else Fraction(scale)
    except (ValueError, ZeroDivisionError):
        raise FogbankError(f"price_scale {scale!r} is not a number") from None
    if value <= 0:
        raise FogbankError(f"price_scale {scale!r} is not positive")
    return value


def _gib(storage):
    """GiB allocated, from a size (`200G`, bytes) or a node's `storage:`."""
    if storage is None:
        return Fraction(0)
    if isinstance(storage, dict):
        storage = storage.get("size")
    from .model import parse_size
    try:
        return Fraction(parse_size(storage), _GIB)
    except (TypeError, ValueError):
        raise FogbankError(f"{storage!r} is not a storage size") from None


def _monthly(type_, kind, gib, scale):
    """(compute, storage) a month, exact, after `scale`."""
    t = _lookup(type_)
    if kind not in KINDS:
        raise FogbankError(f"{kind!r} is not a kind of server ({', '.join(KINDS)})")
    compute = Fraction(t.monthly) * (MANAGED_DB_FACTOR if kind == "managed-db" else 1)
    return compute * scale, gib * STORAGE_PER_GIB * scale


class Price(NamedTuple):
    """A server's price a month, after `price_scale`, to the cent."""
    compute: float
    storage: float
    total: float


def price(type, kind, storage, scale):
    """A server's monthly price (master spec 9.1): its type's, x 1.75 on a
    `managed-db`, plus 0.40 per GiB of `storage` allocated (a size, a
    node's `storage:` mapping, or None), all x `scale` (`price_scale`)."""
    compute, store = _monthly(type, kind, _gib(storage), _scale(scale))
    return Price(_cents(compute), _cents(store), _cents(compute + store))


def transfer_out_per_gib(scale):
    """Data transfer out's rate a GiB (v1.3 master spec 8; capture W2 §2.9):
    0.08 x `scale` (`price_scale`), to the cent. A planning figure only:
    nothing is metered, so `bill` never counts it."""
    return _cents(TRANSFER_OUT_PER_GIB * _scale(scale))


def _cents(value):
    exact = decimal.Decimal(value.numerator) / decimal.Decimal(value.denominator)
    return float(exact.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))


# --- Formulas of the type (master spec 7.4, 10.4) -----------------------

_TOKEN = re.compile(r"\s*(?:(\{memory\}|\{cpu\})|(\d+(?:\.\d+)?)|([-+*/]))")


def is_formula(value):
    """Whether a parameter set's value is a formula rather than a value."""
    return isinstance(value, str) and "{" in value


def _tokens(formula):
    if not isinstance(formula, str):
        raise FogbankError(f"formula {formula!r} is not a string")
    tokens, pos = [], 0
    text = formula.rstrip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if m is None:
            raise FogbankError(f"formula {formula!r}: {text[pos:].strip()!r} is outside "
                               "the grammar ({memory}, {cpu}, numbers and + - * / only)")
        tokens.append(m.group(1) or m.group(2) or m.group(3))
        pos = m.end()
    # operand (operator operand)*
    if not tokens or len(tokens) % 2 == 0 or any(
            (tok in "+-*/") != (i % 2 == 1) for i, tok in enumerate(tokens)):
        raise FogbankError(f"formula {formula!r} is outside the grammar: an operand, "
                           "then operators each followed by an operand")
    return tokens


def evaluate(formula, type):
    """A formula's value for a type (master spec 7.4): `{memory}` (in MB)
    and `{cpu}` with `+ - * /`, the usual precedence, no parentheses.

    A formula using `{memory}` is a memory setting and reads as PostgreSQL
    writes it: whole megabytes (`512MB`), or whole kilobytes, rounded down,
    when not a whole number of megabytes. Otherwise it is a number (an int
    when whole). A formula outside the grammar, dividing by zero or
    negative for the type is refused."""
    tokens = _tokens(formula)
    t = _lookup(type)
    values = {"{memory}": Fraction(t.memory_mib), "{cpu}": Fraction(str(t.cpu))}

    def operand(tok):
        return values[tok] if tok in values else Fraction(tok)

    terms, term = [], operand(tokens[0])
    for op, tok in zip(tokens[1::2], tokens[2::2]):
        value = operand(tok)
        if op == "*":
            term *= value
        elif op == "/":
            if value == 0:
                raise FogbankError(f"formula {formula!r} divides by zero")
            term /= value
        else:
            terms.append(term)
            term = value if op == "+" else -value
    result = sum(terms, term)
    if result < 0:
        raise FogbankError(f"formula {formula!r} is negative at {t.name}")
    if "{memory}" in tokens:
        if result.denominator == 1:
            return f"{result.numerator}MB"
        return f"{int(result * 1024)}kB"
    return result.numerator if result.denominator == 1 else float(result)


# --- The billing period (master spec 9.2) -------------------------------

def _month_later(start):
    year, month = (start.year + 1, 1) if start.month == 12 else (start.year, start.month + 1)
    days = (datetime.date(year + (month == 12), month % 12 + 1, 1)
            - datetime.date(year, month, 1)).days
    return start.replace(year=year, month=month, day=min(start.day, days))


def period(handover, period_start=None):
    """The billing period, (start, end) in game time: the calendar month
    that holds the hand-over, or the month from `provider.period_start`
    (a date or `YYYY-MM-DD`) when the scenario sets one."""
    if period_start is None:
        start = handover.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        try:
            day = (period_start if isinstance(period_start, datetime.date)
                   else datetime.date.fromisoformat(str(period_start)))
        except ValueError:
            raise FogbankError(f"period_start {period_start!r} is not a date") from None
        start = datetime.datetime(day.year, day.month, day.day, tzinfo=handover.tzinfo)
    end = _month_later(start)
    if not start <= handover < end:
        raise FogbankError(f"the hand-over ({handover.isoformat()}) is outside the billing "
                           f"period from {start.isoformat()}")
    return start, end


# --- The bill (master spec 9.2 to 9.4) ----------------------------------

def _time(value, what):
    if isinstance(value, datetime.datetime):
        return value
    try:
        return datetime.datetime.fromisoformat(str(value))
    except ValueError:
        raise FogbankError(f"{what}: {value!r} is not a game time") from None


def _seconds(delta):
    return Fraction(delta.days * 86400 + delta.seconds) + Fraction(delta.microseconds, 10 ** 6)


def _servers(data):
    servers = {}
    for node in data.get("nodes") or []:
        block = node.get("provider")
        if block is not None:
            servers[node["name"]] = block
    return servers


def bill(scenario, events, period, now):
    """The bill of a game's servers at `now`, in game time.

    - `scenario`: the scenario (a loaded one, read through `.data`, or its
      mapping): its `provider:` block and its servers, the nodes with
      `provider:`, at their scenario types.
    - `events`: the provider's events, in any order. An event changes the
      bill when it carries `type:`, the type its `server` runs from `at`
      (game time) on; the provider writes it only for a change applied (a
      resize done, or a rollback to the previous type). Every other event
      is skipped. An event before the period's start sets the type the
      period starts with; one after `now` is not billed yet.
    - `period`: (start, end) in game time, as `period()` gives.

    Each server accrues its type's price at each moment, plus its
    storage's, at the monthly price / 730 an hour (9.2). The forecast is
    the spend to date plus the current rate to the period's end (9.3).
    The result is a mapping ready for the state file: the header, `servers`
    (9.4's per server), `days` (spend by game day), `dimensions` (compute,
    storage) and `changes` (each event that changed the bill, with its
    effect a month)."""
    data = getattr(scenario, "data", scenario)
    block = data.get("provider")
    if not isinstance(block, dict):
        raise FogbankError("the scenario has no provider: block")
    scale = _scale(block.get("price_scale", 1))
    start, end = (_time(period[0], "period start"), _time(period[1], "period end"))
    if not start < end:
        raise FogbankError(f"the period ends ({end.isoformat()}) before it starts "
                           f"({start.isoformat()})")
    now = _time(now, "now")
    servers = _servers(data)

    changes_by_server = {name: [] for name in servers}
    for event in events:
        if "type" not in event:
            continue
        if "at" not in event:
            raise FogbankError(f"event {event!r} has no time")
        server = event.get("server")
        if server not in servers:
            raise FogbankError(f"event {event!r}: {server!r} is not a server of the scenario")
        changes_by_server[server].append((_time(event["at"], "event"), _lookup(event["type"])))

    upto = max(start, min(now, end))                 # spend accrues over [start, upto)
    rate_unit = Fraction(1, HOURS_PER_MONTH * 3600)  # of a monthly price, a second
    day_spend = {}
    dims = {d: {"monthly": Fraction(0), "spend": Fraction(0), "forecast": Fraction(0)}
            for d in ("compute", "storage")}
    rows, changes = [], []

    for name, block_ in servers.items():
        kind = block_.get("kind")
        storage = block_.get("storage")
        gib = _gib(storage)
        current = _lookup(block_.get("type"))
        timeline = sorted(changes_by_server[name], key=lambda c: c[0])
        segments = []                                # (from, to, type) over [start, upto)
        seg_from = start
        for at, new in timeline:
            if at > now:
                break
            if at <= start:
                current = new
                continue
            if new.name == current.name:
                continue
            before, after = _monthly(current, kind, gib, scale), _monthly(new, kind, gib, scale)
            if at < end:
                changes.append((at, name, current.name, new.name, after[0] - before[0]))
            segments.append((seg_from, min(at, upto), current))
            seg_from, current = min(at, upto), new
        segments.append((seg_from, upto, current))

        spend = {"compute": Fraction(0), "storage": Fraction(0)}
        for seg_start, seg_end, t in segments:
            if seg_end <= seg_start:
                continue
            compute, store = _monthly(t, kind, gib, scale)
            spend["compute"] += compute * rate_unit * _seconds(seg_end - seg_start)
            spend["storage"] += store * rate_unit * _seconds(seg_end - seg_start)
            day = seg_start
            while day < seg_end:
                midnight = (day + datetime.timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0)
                piece_end = min(midnight, seg_end)
                key = day.date().isoformat()
                day_spend[key] = day_spend.get(key, Fraction(0)) + (
                    (compute + store) * rate_unit * _seconds(piece_end - day))
                day = piece_end

        monthly = _monthly(current, kind, gib, scale)
        remaining = _seconds(end - upto)
        forecast = {"compute": spend["compute"] + monthly[0] * rate_unit * remaining,
                    "storage": spend["storage"] + monthly[1] * rate_unit * remaining}
        for i, dim in enumerate(("compute", "storage")):
            dims[dim]["monthly"] += monthly[i]
            dims[dim]["spend"] += spend[dim]
            dims[dim]["forecast"] += forecast[dim]
        hours = _seconds(upto - start) / 3600
        rows.append({
            "name": name,
            "kind": kind,
            "type": current.name,
            "storage": storage.get("size") if isinstance(storage, dict) else storage,
            "hours": hours.numerator if hours.denominator == 1 else _cents(hours),
            "monthly": _cents(sum(monthly)),
            "spend": _cents(spend["compute"] + spend["storage"]),
            "forecast": _cents(forecast["compute"] + forecast["storage"]),
        })

    total = {k: dims["compute"][k] + dims["storage"][k] for k in ("monthly", "spend", "forecast")}
    budget = block.get("budget") or {}
    forecast = _cents(total["forecast"])
    limit = budget.get("monthly")
    status = None
    if limit is not None:
        limit = Fraction(str(limit)) if isinstance(limit, float) else Fraction(limit)
        shown = Fraction(str(forecast))
        status = ("over" if shown > limit
                  else "at risk" if shown >= limit * Fraction(9, 10) else "on track")
    return {
        "account": block.get("account"),
        "budget": {"monthly": budget.get("monthly"), "currency": budget.get("currency")},
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "now": now.isoformat(),
        "monthly": _cents(total["monthly"]),
        "spend": _cents(total["spend"]),
        "forecast": forecast,
        "status": status,
        "servers": rows,
        "days": [{"day": day, "spend": _cents(day_spend[day])} for day in sorted(day_spend)],
        "dimensions": {dim: {k: _cents(v) for k, v in figures.items()}
                       for dim, figures in dims.items()},
        "changes": [{"at": at.isoformat(), "server": server, "from": old, "to": new,
                     "effect": _cents(effect)}
                    for at, server, old, new, effect in sorted(changes, key=lambda c: c[0])],
    }
