"""Tests for failure specimen F-05 (the state nobody advances). Each
test is one claim of the lesson, run as an experiment: every entry is
accurate and the record is still wrong, a count by presence cannot
tell a stuck state from one in flight, age against a bound can, an
idle check that counts SUBMITTED as settled calls the chain finished,
and the confirmer advances a state by appending, never by editing."""
import datetime as dt
import unittest

from state_census import (BOUND, CENSUS_AT, RECORDS, census_by_age,
                          census_by_presence, confirm, idle_check,
                          idle_check_as_failed, standing, written)

UTC = dt.timezone.utc


def history(crossing):
    return [r for r in RECORDS if r[2] == crossing]


class RecordTest(unittest.TestCase):
    """The public-record values are what the lesson says they are."""

    def test_pair_311_passed_through_three_states_on_three_entries(self):
        self.assertEqual([(r[0], r[1], r[3]) for r in history("PAIR-000311")],
                         [(891, "PAIR-000311", "PENDING"),
                          (893, "PAIR-000312", "SUBMITTED"),
                          (1611, "PAIR-000671", "SETTLED")])

    def test_it_was_submitted_ten_seconds_after_it_was_written(self):
        pending, submitted, _ = history("PAIR-000311")
        self.assertEqual(round((written(submitted) - written(pending)).total_seconds()), 10)

    def test_it_stood_submitted_nine_days_fifteen_hours_six_minutes(self):
        _, submitted, settled = history("PAIR-000311")
        waited = written(settled) - written(submitted)
        self.assertEqual((waited.days, waited.seconds // 3600, waited.seconds % 3600 // 60), (9, 15, 6))

    def test_twenty_two_crossings_were_ever_submitted_and_all_settled(self):
        crossings = {r[2] for r in RECORDS}
        self.assertEqual(len(crossings), 22)
        for crossing in crossings:
            self.assertEqual([r[3] for r in history(crossing)], ["PENDING", "SUBMITTED", "SETTLED"])

    def test_record_order_is_chain_order(self):
        for crossing in {r[2] for r in RECORDS}:
            h = history(crossing)
            self.assertEqual(h, sorted(h, key=lambda r: r[0]))
            self.assertEqual(h, sorted(h, key=written))


class PresenceTest(unittest.TestCase):
    """A count of states does not separate stuck from in flight."""

    def test_twenty_stood_submitted_at_the_census_moment(self):
        self.assertEqual(census_by_presence(RECORDS, CENSUS_AT), {"SUBMITTED": 20})

    def test_a_healthy_moment_gives_the_same_kind_of_answer(self):
        # Three seconds after PAIR-000716 was written SUBMITTED; it
        # settled seven seconds later. Presence shows one SUBMITTED,
        # exactly as it would for a record abandoned for a month.
        at = dt.datetime(2026, 12, 25, 5, 26, 37, tzinfo=UTC)
        self.assertEqual(census_by_presence(RECORDS, at).get("SUBMITTED"), 1)
        stuck_alone = [r for r in RECORDS if r[2] == "PAIR-000057"]
        self.assertEqual(census_by_presence(stuck_alone, CENSUS_AT).get("SUBMITTED"), 1)


class AgeTest(unittest.TestCase):
    """Age against a bound is the detection."""

    def test_all_twenty_are_stuck_against_one_hour(self):
        verdicts = census_by_age(RECORDS, CENSUS_AT)
        self.assertEqual(len(verdicts), 20)
        self.assertEqual({v[3] for v in verdicts.values()}, {"STUCK"})

    def test_the_oldest_and_youngest_ages(self):
        verdicts = census_by_age(RECORDS, CENSUS_AT)
        ages = sorted((v[2], v[0]) for v in verdicts.values())
        self.assertEqual((ages[-1][1], ages[-1][0].days), ("PAIR-000058", 33))
        self.assertEqual((ages[0][1], ages[0][0].days), ("PAIR-000658", 6))

    def test_pair_312_was_nine_days_fourteen_hours_old(self):
        pair, state, age, verdict = census_by_age(RECORDS, CENSUS_AT)["PAIR-000311"]
        self.assertEqual((pair, state, verdict), ("PAIR-000312", "SUBMITTED", "STUCK"))
        self.assertEqual((age.days, age.seconds // 3600, age.seconds % 3600 // 60), (9, 14, 36))

    def test_the_healthy_moment_is_in_flight(self):
        at = dt.datetime(2026, 12, 25, 5, 26, 37, tzinfo=UTC)
        verdicts = census_by_age(RECORDS, at)
        self.assertEqual(verdicts["PAIR-000715"][3], "IN FLIGHT")
        self.assertLess(verdicts["PAIR-000715"][2], dt.timedelta(seconds=5))

    def test_after_the_cure_the_passage_takes_seconds_or_minutes(self):
        for crossing, most in (("PAIR-000680", 200), ("PAIR-000715", 15)):
            _, submitted, settled = history(crossing)
            self.assertLess((written(settled) - written(submitted)).total_seconds(), most)
            self.assertLess(written(settled) - written(submitted), BOUND)

    def test_the_bound_is_a_judgment_and_changes_the_verdict(self):
        generous = census_by_age(RECORDS, CENSUS_AT, bound=dt.timedelta(days=10))
        self.assertEqual(generous["PAIR-000311"][3], "IN FLIGHT")
        self.assertEqual(generous["PAIR-000057"][3], "STUCK")


class IdleCheckTest(unittest.TestCase):
    """The modelled idle check that counted SUBMITTED as settled."""

    def test_the_failed_check_calls_the_chain_idle(self):
        self.assertTrue(idle_check_as_failed(RECORDS, CENSUS_AT))

    def test_the_corrected_check_does_not(self):
        self.assertFalse(idle_check(RECORDS, CENSUS_AT))

    def test_both_agree_once_everything_has_settled(self):
        end = max(written(r) for r in RECORDS) + dt.timedelta(seconds=1)
        self.assertTrue(idle_check_as_failed(RECORDS, end))
        self.assertTrue(idle_check(RECORDS, end))


class ConfirmerTest(unittest.TestCase):
    """The remediation is a leg that appends."""

    def setUp(self):
        self.before = tuple(r for r in RECORDS if written(r) <= CENSUS_AT)
        self.now = CENSUS_AT + dt.timedelta(minutes=29)
        self.all_settled = {c: "SETTLED" for c in standing(self.before, CENSUS_AT)}

    def test_it_advances_all_twenty(self):
        after = confirm(self.before, self.all_settled, self.now, 1589, 660)
        self.assertEqual(len(after) - len(self.before), 20)
        self.assertEqual(census_by_presence(after, self.now), {"SETTLED": 20})
        self.assertEqual(census_by_age(after, self.now), {})
        self.assertTrue(idle_check(after, self.now))

    def test_every_earlier_entry_stands_unedited(self):
        after = confirm(self.before, self.all_settled, self.now, 1589, 660)
        self.assertEqual(after[:len(self.before)], self.before)
        self.assertIn((893, "PAIR-000312", "PAIR-000311", "SUBMITTED",
                       "2026-12-14T02:23:00.619860+00:00"), after)

    def test_a_crossing_without_a_receipt_is_left_standing(self):
        receipts = dict(self.all_settled)
        del receipts["PAIR-000311"]
        after = confirm(self.before, receipts, self.now, 1589, 660)
        self.assertEqual(len(after) - len(self.before), 19)
        self.assertEqual(list(census_by_age(after, self.now)), ["PAIR-000311"])

    def test_a_failed_receipt_is_recorded_as_failed_not_settled(self):
        receipts = dict(self.all_settled, **{"PAIR-000311": "FAILED_TERMINAL"})
        after = confirm(self.before, receipts, self.now, 1589, 660)
        self.assertEqual(standing(after, self.now)["PAIR-000311"][3], "FAILED_TERMINAL")

    def test_a_receipt_that_neither_settles_nor_fails_is_refused(self):
        with self.assertRaises(ValueError):
            confirm(self.before, {"PAIR-000311": "SUBMITTED"}, self.now, 1589, 660)

    def test_running_it_twice_writes_nothing_more(self):
        once = confirm(self.before, self.all_settled, self.now, 1589, 660)
        twice = confirm(once, self.all_settled, self.now + dt.timedelta(minutes=1), 1700, 700)
        self.assertEqual(once, twice)


if __name__ == "__main__":
    unittest.main()
