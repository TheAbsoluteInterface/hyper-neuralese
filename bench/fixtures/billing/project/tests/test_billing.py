from datetime import date
from unittest import TestCase

from billing import charge, periods


class CalendarTests(TestCase):
    def test_full_month(self):
        self.assertEqual(charge(1234, date(2024, 2, 1), date(2024, 3, 1)), 1234)

    def test_cross_year(self):
        self.assertEqual(list(periods(date(2023, 12, 30), date(2024, 2, 5))), [
            (date(2023, 12, 30), 2, 31), (date(2024, 1, 1), 31, 31),
            (date(2024, 2, 1), 4, 29)])

    def test_half_cent(self):
        self.assertEqual(charge(15, date(2025, 4, 1), date(2025, 4, 2)), 1)

    def test_round_invoice_once(self):
        self.assertEqual(charge(10, date(2025, 3, 31), date(2025, 4, 2)), 1)

    def test_empty(self):
        self.assertEqual(charge(-1, date.min, date.min), 0)

    def test_reversed(self):
        with self.assertRaises(ValueError):
            charge(1, date(2025, 3, 1), date(2025, 2, 1))
