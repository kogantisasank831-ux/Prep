import unittest
from datetime import date

from shelfmark.dates import due_date


class DateTests(unittest.TestCase):
    def test_never_due_on_a_sunday(self) -> None:
        self.assertEqual(due_date(date(2026, 3, 1), 21), date(2026, 3, 23))
