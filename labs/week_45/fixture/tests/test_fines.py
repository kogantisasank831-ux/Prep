import unittest
from datetime import date

from shelfmark.fines import calculate_fine
from shelfmark.models import Loan, Member


class FineTests(unittest.TestCase):
    def loan(self, child: bool = False) -> Loan:
        member = Member(1, "Ada", "ada@example.org", child=child)
        return Loan(1, member, "B-100", date(2026, 3, 2))

    def test_sundays_are_free(self) -> None:
        self.assertEqual(calculate_fine(self.loan(), date(2026, 3, 9)), 120)

    def test_children_are_never_charged(self) -> None:
        self.assertEqual(calculate_fine(self.loan(True), date(2026, 5, 1)), 0)

    def test_the_cap(self) -> None:
        self.assertEqual(calculate_fine(self.loan(), date(2026, 12, 1)), 800)
