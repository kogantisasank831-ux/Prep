import unittest
from datetime import date

from shelfmark.models import Loan, Member
from shelfmark.nightly import run_nightly
from shelfmark.store import Store


class NightlyTests(unittest.TestCase):
    def test_overdue_loans_get_a_notice(self) -> None:
        member = Member(1, "Ada", "ada@example.org")
        loan = Loan(1, member, "B-100", date(2026, 3, 2))
        store = Store()
        store.save_loan(loan)
        summary = run_nightly(store, [loan], [], date(2026, 3, 4))
        self.assertEqual(summary["overdue_notices"], 1)
        self.assertEqual(summary["fines_building"], "£0.40")
