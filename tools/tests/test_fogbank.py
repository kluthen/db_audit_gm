"""Fogbank Cloud's types, prices, formulas and bill (tools/gm/fogbank.py).

v1.1 master spec 6.3, 9.1 to 9.4, 13; definition of done item 7.
"""

import copy
import datetime
import decimal
import unittest
from fractions import Fraction

from tools.gm import fogbank

HOUR = datetime.timedelta(hours=1)

# The example scenario, skerrow-ferries-cloud (master spec 12): its
# provider blocks as its draft scenario.yaml states them, restated here so
# the test does not follow the draft when the build moves it.
EXAMPLE = {
    "id": "skerrow-ferries-cloud",
    "provider": {
        "account": "Skerrow Ferries Ltd",
        "budget": {"monthly": 850, "currency": "€"},
        "price_scale": 3,
    },
    "nodes": [
        {"name": "bastion", "role": "bastion"},
        {"name": "bookings", "provider": {
            "kind": "managed-db", "type": "mem.l",
            "storage": {"size": "200G", "class": "standard"}}},
        {"name": "old-bookings", "provider": {
            "kind": "vm", "type": "std.l",
            "storage": {"size": "50G", "class": "standard"}}},
        {"name": "booking-app", "provider": {
            "kind": "vm", "type": "std.s",
            "storage": {"size": "10G", "class": "standard"}}},
        {"name": "settlement", "provider": {
            "kind": "vm", "type": "std.s",
            "storage": {"size": "10G", "class": "standard"}}},
    ],
}

# The expected changes (master spec 12; gm/notes.md): f2 removes
# old-bookings, f3 brings bookings to mem.m, f4 its storage to 20 GiB, f1
# brings settlement to std.m.
def after_expected_changes(scenario):
    changed = copy.deepcopy(scenario)
    changed["nodes"] = [n for n in changed["nodes"] if n["name"] != "old-bookings"]
    for node in changed["nodes"]:
        if node["name"] == "bookings":
            node["provider"]["type"] = "mem.m"
            node["provider"]["storage"]["size"] = "20G"
        if node["name"] == "settlement":
            node["provider"]["type"] = "std.m"
    return changed


def one_server(type_, kind="vm", storage="10G", scale=1):
    return {
        "provider": {"account": "A", "budget": {"monthly": 100, "currency": "€"},
                     "price_scale": scale},
        "nodes": [{"name": "app", "provider": {
            "kind": kind, "type": type_, "storage": {"size": storage, "class": "standard"}}}],
    }


def cents(value):
    """An exact amount rounded half up to the cent."""
    value = Fraction(value)
    exact = decimal.Decimal(value.numerator) / decimal.Decimal(value.denominator)
    return float(exact.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))


NOVEMBER = (datetime.datetime(2026, 11, 1), datetime.datetime(2026, 12, 1))
HANDOVER = datetime.datetime(2026, 11, 24, 14, 0)
# A period of exactly one pricing month (730 hours, master spec 9.1).
PRICING_MONTH = (datetime.datetime(2026, 11, 1), datetime.datetime(2026, 11, 1) + 730 * HOUR)


class TestLadder(unittest.TestCase):

    def test_the_types_in_ladder_order(self):
        self.assertEqual(list(fogbank.ladder()), [
            "std.s", "std.m", "std.l", "std.xl", "std.2xl",
            "mem.s", "mem.m", "mem.l", "mem.xl"])

    def test_figures_of_master_spec_6_3(self):
        ladder = fogbank.ladder()
        mib = 1024 ** 2
        expected = {
            "std.s": (0.25, 256), "std.m": (0.5, 512), "std.l": (1, 1024),
            "std.xl": (2, 2048), "std.2xl": (4, 4096),
            "mem.s": (0.25, 512), "mem.m": (0.5, 1024), "mem.l": (1, 2048),
            "mem.xl": (2, 4096),
        }
        for name, (cpu, memory) in expected.items():
            with self.subTest(name):
                self.assertEqual(ladder[name].cpu, cpu)
                self.assertEqual(ladder[name].memory, memory * mib)
                self.assertEqual(ladder[name].memory_mib, memory)

    def test_each_size_doubles_and_each_family_keeps_its_ratio(self):
        ladder = fogbank.ladder()
        for family, ratio in (("std", 1), ("mem", 2)):
            types = [t for t in ladder.values() if t.family == family]
            for small, big in zip(types, types[1:]):
                self.assertEqual(big.cpu, 2 * small.cpu)
                self.assertEqual(big.memory, 2 * small.memory)
            for t in types:
                self.assertEqual(t.memory_mib / 1024, ratio * t.cpu)

    def test_mem_has_no_2xl(self):
        self.assertNotIn("mem.2xl", fogbank.ladder())

    def test_the_console_wording(self):
        ladder = fogbank.ladder()
        self.assertEqual(ladder["std.m"].label, "Standard, size M: 0.5 vCPU, 512 MiB")
        self.assertEqual(ladder["mem.l"].label, "Memory, size L: 1 vCPU, 2 GiB")
        self.assertEqual(ladder["std.2xl"].label, "Standard, size 2XL: 4 vCPU, 4 GiB")

    def test_a_copy_each_call(self):
        fogbank.ladder().clear()
        self.assertIn("std.s", fogbank.ladder())


class TestPrice(unittest.TestCase):

    def test_the_price_list_of_master_spec_9_1(self):
        expected = {"std.s": 15, "std.m": 30, "std.l": 60, "std.xl": 120, "std.2xl": 240,
                    "mem.s": 20, "mem.m": 40, "mem.l": 80, "mem.xl": 160}
        for name, monthly in expected.items():
            with self.subTest(name):
                p = fogbank.price(name, "vm", None, 1)
                self.assertEqual((p.compute, p.storage, p.total), (monthly, 0, monthly))
                self.assertEqual(fogbank.ladder()[name].monthly, monthly)

    def test_managed_db_is_its_type_times_1_75(self):
        self.assertEqual(fogbank.price("mem.l", "managed-db", None, 1).compute, 140)
        self.assertEqual(fogbank.price("std.s", "managed-db", None, 1).compute, 26.25)

    def test_storage_0_40_per_gib_allocated(self):
        self.assertEqual(fogbank.price("std.s", "vm", "200G", 1).storage, 80)
        self.assertEqual(fogbank.price("std.s", "vm", {"size": "10G", "class": "standard"},
                                       1).storage, 4)
        self.assertEqual(fogbank.price("std.s", "vm", "512M", 1).storage, 0.2)
        self.assertEqual(fogbank.price("std.s", "vm", 1024 ** 3, 1).storage, 0.4)

    def test_price_scale_scales_every_line(self):
        one = fogbank.price("mem.l", "managed-db", "200G", 1)
        three = fogbank.price("mem.l", "managed-db", "200G", 3)
        self.assertEqual((three.compute, three.storage, three.total),
                         (3 * one.compute, 3 * one.storage, 3 * one.total))
        self.assertEqual(fogbank.price("std.m", "vm", "10G", 1.5).total, 51)

    def test_the_example_servers(self):
        self.assertEqual(fogbank.price("mem.l", "managed-db", "200G", 3), (420, 240, 660))
        self.assertEqual(fogbank.price("std.l", "vm", "50G", 3), (180, 60, 240))
        self.assertEqual(fogbank.price("std.s", "vm", "10G", 3), (45, 12, 57))

    def test_refusals(self):
        for args in (("std.3xl", "vm", None, 1), ("mem.2xl", "vm", None, 1),
                     ("std.s", "container", None, 1), ("std.s", "vm", None, 0),
                     ("std.s", "vm", None, -1), ("std.s", "vm", "lots", 1),
                     ("std.s", "vm", None, True)):
            with self.subTest(args), self.assertRaises(fogbank.FogbankError):
                fogbank.price(*args)


class TestTransferOut(unittest.TestCase):
    """Data transfer out's rate (v1.3 master spec 8; capture W2 §2.9)."""

    def test_0_08_a_gib_before_price_scale(self):
        self.assertEqual(fogbank.TRANSFER_OUT_PER_GIB, Fraction(2, 25))
        self.assertEqual(fogbank.transfer_out_per_gib(1), 0.08)
        self.assertEqual(fogbank.transfer_out_per_gib(None), 0.08)

    def test_scaled_and_rounded_to_the_cent(self):
        self.assertEqual(fogbank.transfer_out_per_gib(3), 0.24)
        self.assertEqual(fogbank.transfer_out_per_gib(1.5), 0.12)
        self.assertEqual(fogbank.transfer_out_per_gib("0.3"), 0.02)    # 0.024, half up
        self.assertEqual(fogbank.transfer_out_per_gib("0.4375"), 0.04)  # 0.035, half up

    def test_a_bad_scale_is_refused(self):
        for scale in (0, -1, True, "lots"):
            with self.subTest(scale), self.assertRaises(fogbank.FogbankError):
                fogbank.transfer_out_per_gib(scale)


class TestEvaluate(unittest.TestCase):

    def test_memory_formulas_in_megabytes(self):
        self.assertEqual(fogbank.evaluate("{memory}/4", "mem.l"), "512MB")
        self.assertEqual(fogbank.evaluate("{memory}/4", "std.s"), "64MB")
        self.assertEqual(fogbank.evaluate("{memory} * 3 / 4", "std.l"), "768MB")

    def test_a_fraction_of_a_megabyte_is_written_in_kilobytes(self):
        self.assertEqual(fogbank.evaluate("{memory}/3", "std.s"), "87381kB")

    def test_cpu_formulas_are_numbers(self):
        self.assertEqual(fogbank.evaluate("{cpu}*2", "std.l"), 2)
        self.assertEqual(fogbank.evaluate("{cpu} * 2", "std.s"), 0.5)
        self.assertEqual(fogbank.evaluate("{cpu}+1", "mem.xl"), 3)

    def test_precedence_and_left_association(self):
        self.assertEqual(fogbank.evaluate("{cpu}+{cpu}*2", "std.l"), 3)
        self.assertEqual(fogbank.evaluate("{cpu}*8/2/2", "std.l"), 2)
        self.assertEqual(fogbank.evaluate("{cpu}*4-2-1", "std.l"), 1)
        self.assertEqual(fogbank.evaluate("{memory}-{memory}/2", "std.l"), "512MB")

    def test_decimal_numbers(self):
        self.assertEqual(fogbank.evaluate("{memory}*0.75", "std.l"), "768MB")

    def test_recomputed_for_each_type(self):
        self.assertEqual([fogbank.evaluate("{memory}/4", t) for t in ("mem.m", "mem.l")],
                         ["256MB", "512MB"])
        self.assertEqual(fogbank.evaluate("{memory}/4", fogbank.ladder()["mem.xl"]), "1024MB")

    def test_a_formula_outside_the_grammar_is_refused(self):
        for formula in ("8MB", "{memory}/4MB", "({memory})/4", "{memory}**2", "{memory}//4",
                        "{memory}%4", "-{cpu}", "{cpu}*-1", "{disk}/4", "{Memory}/4",
                        "{memory}/", "/4", "{memory}{cpu}", "{memory} 4", "", "   ",
                        "{memory}/4; DROP", "__import__('os')", "{memory}/1e3",
                        "{memory}/0", "{cpu}-{cpu}/0.5*2-1", "{memory}-{memory}*2"):
            with self.subTest(formula), self.assertRaises(fogbank.FogbankError):
                fogbank.evaluate(formula, "std.l")

    def test_not_a_string_or_not_a_type(self):
        with self.assertRaises(fogbank.FogbankError):
            fogbank.evaluate(4, "std.l")
        with self.assertRaises(fogbank.FogbankError):
            fogbank.evaluate("{memory}/4", "std.3xl")

    def test_is_formula(self):
        self.assertTrue(fogbank.is_formula("{memory}/4"))
        self.assertFalse(fogbank.is_formula("128MB"))
        self.assertFalse(fogbank.is_formula(100))


class TestPeriod(unittest.TestCase):

    def test_the_calendar_month_that_holds_the_handover(self):
        self.assertEqual(fogbank.period(HANDOVER), NOVEMBER)
        self.assertEqual(fogbank.period(datetime.datetime(2026, 12, 31, 23, 0)),
                         (datetime.datetime(2026, 12, 1), datetime.datetime(2027, 1, 1)))

    def test_period_start_sets_another_first_day(self):
        self.assertEqual(fogbank.period(HANDOVER, "2026-11-15"),
                         (datetime.datetime(2026, 11, 15), datetime.datetime(2026, 12, 15)))
        self.assertEqual(fogbank.period(HANDOVER, datetime.date(2026, 11, 15)),
                         (datetime.datetime(2026, 11, 15), datetime.datetime(2026, 12, 15)))

    def test_a_handover_before_period_start_is_refused(self):
        with self.assertRaises(fogbank.FogbankError):
            fogbank.period(HANDOVER, "2026-11-25")

    def test_keeps_the_handovers_time_zone(self):
        handover = HANDOVER.replace(tzinfo=datetime.timezone.utc)
        start, end = fogbank.period(handover)
        self.assertEqual(start.tzinfo, datetime.timezone.utc)
        self.assertEqual(end - start, datetime.timedelta(days=30))


class TestExampleBill(unittest.TestCase):
    """Definition of done item 7: 1 014 € at hand-over, 393 € after the
    expected changes, to the cent."""

    def test_1014_a_month_at_handover(self):
        bill = fogbank.bill(EXAMPLE, [], NOVEMBER, HANDOVER)
        self.assertEqual(bill["monthly"], 1014.00)
        self.assertEqual({s["name"]: s["monthly"] for s in bill["servers"]},
                         {"bookings": 660.00, "old-bookings": 240.00,
                          "booking-app": 57.00, "settlement": 57.00})
        self.assertEqual(bill["dimensions"]["compute"]["monthly"], 690.00)
        self.assertEqual(bill["dimensions"]["storage"]["monthly"], 324.00)

    def test_a_pricing_month_forecasts_1014(self):
        bill = fogbank.bill(EXAMPLE, [], PRICING_MONTH, PRICING_MONTH[0] + 254 * HOUR)
        self.assertEqual(bill["forecast"], 1014.00)
        self.assertEqual(bill["spend"], cents(Fraction(1014 * 254, 730)))

    def test_spend_and_forecast_at_handover_in_november(self):
        # 23 days and 14 hours accrued at 1 014 € per 730 hours, then the
        # same rate to 30 November's end: a 720-hour month (master spec 9.2, 9.3).
        bill = fogbank.bill(EXAMPLE, [], NOVEMBER, HANDOVER)
        hours = 23 * 24 + 14
        self.assertEqual(bill["spend"], cents(Fraction(1014 * hours, 730)))
        self.assertEqual(bill["spend"], 786.20)
        self.assertEqual(bill["forecast"], cents(Fraction(1014 * 720, 730)))
        self.assertEqual(bill["forecast"], 1000.11)
        self.assertEqual(bill["status"], "over")
        self.assertEqual(bill["budget"], {"monthly": 850, "currency": "€"})
        self.assertEqual(bill["account"], "Skerrow Ferries Ltd")
        for server in bill["servers"]:
            self.assertEqual(server["hours"], hours)

    def test_393_after_the_expected_changes(self):
        changed = after_expected_changes(EXAMPLE)
        bill = fogbank.bill(changed, [], PRICING_MONTH, PRICING_MONTH[0])
        self.assertEqual(bill["monthly"], 393.00)
        self.assertEqual(bill["forecast"], 393.00)
        total = sum(fogbank.price(n["provider"]["type"], n["provider"]["kind"],
                                  n["provider"]["storage"], 3).total
                    for n in changed["nodes"] if "provider" in n)
        self.assertEqual(total, 393)

    def test_the_savings_of_the_notes(self):
        self.assertEqual(fogbank.price("std.l", "vm", "50G", 3).total, 240)        # f2
        self.assertEqual(fogbank.price("mem.l", "managed-db", None, 3).total
                         - fogbank.price("mem.m", "managed-db", None, 3).total, 210)  # f3
        self.assertEqual(fogbank.price("std.s", "vm", "200G", 3).storage
                         - fogbank.price("std.s", "vm", "20G", 3).storage, 216)    # f4
        self.assertEqual(fogbank.price("std.m", "vm", None, 3).total
                         - fogbank.price("std.s", "vm", None, 3).total, 45)        # f1

    def test_the_bastion_is_not_a_server(self):
        bill = fogbank.bill(EXAMPLE, [], NOVEMBER, HANDOVER)
        self.assertNotIn("bastion", [s["name"] for s in bill["servers"]])

    def test_resizes_after_handover_reach_393_with_the_proposals(self):
        # The players resize settlement and bookings; the other two changes
        # are proposals (Fogbank neither removes a server nor shrinks storage).
        events = [{"at": HANDOVER + HOUR, "server": "settlement", "type": "std.m"},
                  {"at": HANDOVER + 2 * HOUR, "server": "bookings", "type": "mem.m"}]
        bill = fogbank.bill(EXAMPLE, events, NOVEMBER, HANDOVER + 3 * HOUR)
        self.assertEqual(bill["monthly"], 1014.00 + 45 - 210)
        self.assertEqual(bill["monthly"] - 240 - 216, 393.00)
        self.assertEqual([(c["server"], c["from"], c["to"], c["effect"]) for c in bill["changes"]],
                         [("settlement", "std.s", "std.m", 45.00),
                          ("bookings", "mem.l", "mem.m", -210.00)])


class TestAccrual(unittest.TestCase):

    def test_a_mid_month_resize_accrues_each_type_for_its_own_hours(self):
        resize = datetime.datetime(2026, 11, 15, 12, 0)
        events = [{"at": resize, "server": "app", "type": "std.m"}]
        scenario = one_server("std.s", storage="10G")
        bill = fogbank.bill(scenario, events, NOVEMBER, NOVEMBER[1])
        before, after = 14 * 24 + 12, 15 * 24 + 12
        compute = Fraction(15 * before + 30 * after, 730)
        storage = Fraction(4 * 720, 730)
        server = bill["servers"][0]
        self.assertEqual(server["spend"], cents(compute + storage))
        self.assertEqual(bill["dimensions"]["compute"]["spend"], cents(compute))
        self.assertEqual(bill["dimensions"]["storage"]["spend"], cents(storage))
        self.assertEqual(server["hours"], 720)
        self.assertEqual(server["type"], "std.m")

    def test_fractional_hours_show_to_two_decimals(self):
        # 134 h 33 min 25 s is 134.556944... hours: the bill shows 134.56,
        # and the spend still accrues on the exact seconds.
        seconds = 134 * 3600 + 33 * 60 + 25
        upto = NOVEMBER[0] + datetime.timedelta(seconds=seconds)
        bill = fogbank.bill(one_server("std.s", storage="10G"), [], NOVEMBER, upto)
        server = bill["servers"][0]
        self.assertEqual(server["hours"], 134.56)
        self.assertEqual(server["spend"], cents(Fraction((15 + 4) * seconds, 730 * 3600)))

    def test_the_resize_is_a_step_in_spend_by_day(self):
        resize = datetime.datetime(2026, 11, 15, 0, 0)
        events = [{"at": resize, "server": "app", "type": "std.l"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, NOVEMBER[1])
        days = bill["days"]
        self.assertEqual(len(days), 30)
        self.assertEqual(days[0]["day"], "2026-11-01")
        self.assertEqual(days[13]["spend"], cents(Fraction(15 * 24, 730)))
        self.assertEqual(days[14]["spend"], cents(Fraction(60 * 24, 730)))

    def test_a_resize_within_a_day_splits_the_day(self):
        events = [{"at": "2026-11-02T06:00:00", "server": "app", "type": "std.m"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER,
                            datetime.datetime(2026, 11, 2, 18, 0))
        self.assertEqual([d["spend"] for d in bill["days"]],
                         [cents(Fraction(15 * 24, 730)),
                          cents(Fraction(15 * 6 + 30 * 12, 730))])

    def test_the_forecast_is_spend_plus_the_current_rate_to_the_end(self):
        now = datetime.datetime(2026, 11, 10)
        events = [{"at": datetime.datetime(2026, 11, 5), "server": "app", "type": "mem.m"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, now)
        spend = Fraction(15 * 96 + 40 * 120, 730)
        self.assertEqual(bill["spend"], cents(spend))
        self.assertEqual(bill["forecast"], cents(spend + Fraction(40 * 504, 730)))
        self.assertEqual(bill["servers"][0]["forecast"], bill["forecast"])

    def test_an_event_after_now_is_not_billed_yet(self):
        now = datetime.datetime(2026, 11, 10)
        events = [{"at": now + HOUR, "server": "app", "type": "std.xl"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, now)
        self.assertEqual(bill["monthly"], 15)
        self.assertEqual(bill["changes"], [])

    def test_an_event_before_the_period_sets_its_starting_type(self):
        events = [{"at": datetime.datetime(2026, 10, 20), "server": "app", "type": "std.m"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, NOVEMBER[1])
        self.assertEqual(bill["spend"], cents(Fraction(30 * 720, 730)))
        self.assertEqual(bill["changes"], [])

    def test_an_event_without_a_type_does_not_change_the_bill(self):
        events = [{"at": datetime.datetime(2026, 11, 5), "server": "app", "action": "reboot"},
                  {"at": datetime.datetime(2026, 11, 6), "server": "app", "type": "std.s"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, NOVEMBER[1])
        self.assertEqual(bill["spend"], cents(Fraction(15 * 720, 730)))
        self.assertEqual(bill["changes"], [])

    def test_events_in_any_order(self):
        events = [{"at": datetime.datetime(2026, 11, 20), "server": "app", "type": "std.s"},
                  {"at": datetime.datetime(2026, 11, 10), "server": "app", "type": "std.m"}]
        bill = fogbank.bill(one_server("std.s", storage="0G"), events, NOVEMBER, NOVEMBER[1])
        self.assertEqual(bill["spend"], cents(Fraction(15 * 480 + 30 * 240, 730)))
        self.assertEqual([(c["from"], c["to"], c["effect"]) for c in bill["changes"]],
                         [("std.s", "std.m", 15.0), ("std.m", "std.s", -15.0)])
        self.assertEqual(bill["changes"][0]["at"], "2026-11-10T00:00:00")

    def test_before_the_period_nothing_is_spent(self):
        bill = fogbank.bill(one_server("std.s", storage="0G"), [], NOVEMBER,
                            datetime.datetime(2026, 10, 30))
        self.assertEqual((bill["spend"], bill["forecast"], bill["days"]),
                         (0, cents(Fraction(15 * 720, 730)), []))

    def test_after_the_period_spend_stops_at_its_end(self):
        bill = fogbank.bill(one_server("std.s", storage="0G"), [], NOVEMBER,
                            datetime.datetime(2026, 12, 3))
        self.assertEqual(bill["spend"], bill["forecast"])
        self.assertEqual(len(bill["days"]), 30)

    def test_price_scale_scales_every_line_of_the_bill(self):
        events = [{"at": datetime.datetime(2026, 11, 15), "server": "app", "type": "std.m"}]
        now = datetime.datetime(2026, 11, 20)
        one = fogbank.bill(one_server("std.s", scale=1), events, PRICING_MONTH, now)
        three = fogbank.bill(one_server("std.s", scale=3), events, PRICING_MONTH, now)
        for key in ("monthly", "spend", "forecast"):
            self.assertAlmostEqual(three[key], 3 * one[key], delta=0.015)
        for dim in ("compute", "storage"):
            for key in ("monthly", "spend", "forecast"):
                self.assertAlmostEqual(three["dimensions"][dim][key],
                                       3 * one["dimensions"][dim][key], delta=0.015)
        for a, b in zip(one["days"], three["days"]):
            self.assertAlmostEqual(b["spend"], 3 * a["spend"], delta=0.015)
        self.assertEqual(three["changes"][0]["effect"], 3 * one["changes"][0]["effect"])

    def test_status_against_the_budget(self):
        # forecast 15 * 720 / 730 = 14.79 at std.s, 29.59 at std.m
        def status(budget, type_="std.s"):
            scenario = one_server(type_, storage="0G")
            scenario["provider"]["budget"]["monthly"] = budget
            return fogbank.bill(scenario, [], NOVEMBER, HANDOVER)["status"]
        self.assertEqual(status(20), "on track")
        self.assertEqual(status(16), "at risk")
        self.assertEqual(status(14.79), "at risk")
        self.assertEqual(status(14), "over")

    def test_refusals(self):
        scenario = one_server("std.s")
        for events in ([{"at": HANDOVER, "server": "nobody", "type": "std.m"}],
                       [{"at": HANDOVER, "server": "app", "type": "std.3xl"}],
                       [{"server": "app", "type": "std.m"}],
                       [{"at": "yesterday", "server": "app", "type": "std.m"}]):
            with self.subTest(events), self.assertRaises(fogbank.FogbankError):
                fogbank.bill(scenario, events, NOVEMBER, HANDOVER)
        with self.assertRaises(fogbank.FogbankError):
            fogbank.bill(scenario, [], (NOVEMBER[1], NOVEMBER[0]), HANDOVER)
        with self.assertRaises(fogbank.FogbankError):
            fogbank.bill({"nodes": scenario["nodes"]}, [], NOVEMBER, HANDOVER)

    def test_a_loaded_scenario_is_read_through_its_data(self):
        class Loaded:
            data = EXAMPLE
        self.assertEqual(fogbank.bill(Loaded(), [], NOVEMBER, HANDOVER)["monthly"], 1014.00)

    def test_default_scale_is_one(self):
        scenario = one_server("std.s", storage="0G")
        del scenario["provider"]["price_scale"]
        self.assertEqual(fogbank.bill(scenario, [], NOVEMBER, HANDOVER)["monthly"], 15)


if __name__ == "__main__":
    unittest.main()
