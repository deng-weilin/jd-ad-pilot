import unittest
from decimal import Decimal as D
from day02 import example, review
from engine import fit_prior


class Day02(unittest.TestCase):
    def setUp(self):
        self.rows = list(example(False))

    def test_identical_rate_different_warning(self):
        a, b, ok = review(self.rows)
        _, other, warning = review(list(example(True)))
        self.assertEqual((a["rate"], b["rate"], other["rate"]), (D(".1"), D(".08"), D(".08")))
        self.assertNotEqual(ok, warning)
        self.assertIn("回落", warning[0])

    def test_missing_day(self):
        with self.assertRaises(ValueError):
            review(self.rows[1:])

    def test_duplicate(self):
        self.rows[0] = self.rows[1]
        with self.assertRaises(ValueError):
            review(self.rows)

    def test_gap(self):
        self.rows[-1]["日期"] = "2026-01-15"
        with self.assertRaises(ValueError):
            review(self.rows)

    def test_scope(self):
        self.rows[2]["店铺"] = "另一家"
        with self.assertRaises(ValueError):
            review(self.rows)

    def test_values(self):
        for v in ("", None, "NaN", "-1", "2.5"):
            self.rows[3]["总访客"] = v
            with self.assertRaises(ValueError):
                review(self.rows)

    def test_zero_day(self):
        self.rows[1]["销售额"] = 0
        a, _, flags = review(self.rows[::-1])
        self.assertEqual(a["rate"], D(7000) / 60000)
        self.assertIn("单日销售为零", flags[0])

    def test_zero_week(self):
        for row in self.rows[:7]:
            row["销售额"] = 0
        with self.assertRaises(ValueError):
            review(self.rows)

    def test_14_days_leave_only_seven_mature_days(self):
        # As of Jan 15, Jan 1-7 are eligible, Jan 8-14 are too recent.
        history = [dict(date=r["日期"], available="2026-01-15", cohort="demo",
                        clicks=80, revenue=800 if i<7 else 90000)
                   for i, r in enumerate(self.rows)]
        self.assertEqual(fit_prior(history, "2026-01-15", "demo"), 10)
        with self.assertRaises(ValueError):
            fit_prior(history[1:], "2026-01-15", "demo")
