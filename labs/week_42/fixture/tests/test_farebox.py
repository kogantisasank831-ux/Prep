import unittest

from farebox import fares, receipts, refunds, timetable


class FareTests(unittest.TestCase):
    def test_single(self) -> None:
        self.assertEqual(fares.single_fare(2), 250)
        with self.assertRaises(ValueError):
            fares.single_fare(9)

    def test_even_child_fare(self) -> None:
        self.assertEqual(fares.child_fare(2), 125)

    def test_small_day_and_small_group(self) -> None:
        self.assertEqual(fares.day_total([185, 185]), 370)
        self.assertEqual(fares.group_fare(185, 2), 370)

    def test_zones_outbound(self) -> None:
        self.assertEqual(fares.zones_between(1, 3), 3)


class RefundTests(unittest.TestCase):
    def test_unused_ticket_keeps_the_fee(self) -> None:
        self.assertEqual(refunds.refund_unused(500), 400)

    def test_short_delay(self) -> None:
        self.assertEqual(refunds.refund_delay(500, 10), 0)


class ReceiptTests(unittest.TestCase):
    def test_format(self) -> None:
        self.assertEqual(receipts.format_pence(1205), "£12.05")

    def test_change(self) -> None:
        self.assertEqual(receipts.change(65), [50, 10, 5])
        with self.assertRaises(ValueError):
            receipts.change(3)


class TimetableTests(unittest.TestCase):
    def test_next_bus(self) -> None:
        self.assertEqual(timetable.next_departure(["06:10", "22:00"], "07:00"), "22:00")

    def test_none_after_the_last_bus(self) -> None:
        self.assertIsNone(timetable.next_departure(["06:10", "22:00"], "22:30"))


if __name__ == "__main__":
    unittest.main()
