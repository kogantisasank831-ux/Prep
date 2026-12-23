import unittest
from datetime import date

from shelfmark.desk import Desk
from shelfmark.models import Member


class DeskTests(unittest.TestCase):
    def test_a_late_return_is_charged(self) -> None:
        desk = Desk(date(2026, 3, 2))
        desk.lend(Member(1, "Ada", "ada@example.org"), "B-100")
        desk.today = date(2026, 3, 25)
        self.assertEqual(desk.take_back(desk.loans[0]), "Fine: £0.40")
        desk.shut()
