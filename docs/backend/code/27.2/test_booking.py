import threading
import unittest

from booking import HoldExpired, SeatTaken, Show
from checkout import buy
from checkout_exercise import FakeGateway


class BookingTests(unittest.TestCase):
    def test_all_seats_or_none(self):
        show = Show(["A1", "A2"])
        show.hold("asha", ["A1"], 0)
        with self.assertRaises(SeatTaken):
            show.hold("ben", ["A1", "A2"], 0)
        self.assertEqual(show.available(0), ["A2"])

    def test_a_hold_ends_exactly_at_its_expiry(self):
        show = Show(["A1"])
        hold = show.hold("asha", ["A1"], 0)
        self.assertEqual(show.available(299), [])
        with self.assertRaises(HoldExpired):
            show.confirm(hold, 300)
        self.assertEqual(show.available(300), ["A1"])

    def test_confirming_again_returns_the_same_sale(self):
        show = Show(["A1"])
        hold = show.hold("asha", ["A1"], 0)
        self.assertEqual(show.confirm(hold, 1), ["A1"])
        self.assertEqual(show.confirm(hold, 9999), ["A1"])
        self.assertEqual(show.available(10_000), [])

    def test_buying_twice_does_not_refund(self):
        show, gateway = Show(["A1"]), FakeGateway()
        hold = show.hold("asha", ["A1"], 0)
        for _ in range(2):
            self.assertEqual(
                buy(show, gateway, hold, 500, lambda: 1), ["A1"])
        self.assertNotIn("refund", gateway.log)

    def test_one_seat_many_buyers(self):
        show = Show(["A1"])
        winners = []

        def buyer(n):
            try:
                winners.append(show.hold(f"b{n}", ["A1"], 0))
            except SeatTaken:
                pass

        threads = [threading.Thread(target=buyer, args=(n,))
                   for n in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(winners), 1)


if __name__ == "__main__":
    unittest.main()
