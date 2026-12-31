import threading
import unittest

from parking import ParkingError, ParkingLot, hourly


class ParkingTests(unittest.TestCase):
    def test_hours_are_rounded_up(self):
        self.assertEqual([hourly(m) for m in (0, 60, 61, 120, 121)],
                         [40, 40, 80, 80, 120])

    def test_a_freed_spot_is_used_again(self):
        lot = ParkingLot({"large": ["L1"]})
        ticket = lot.park("V1", "van", 0)
        lot.leave(ticket.number, 10)
        self.assertEqual(lot.park("V2", "van", 11).spot, "L1")

    def test_a_car_never_takes_a_small_spot(self):
        lot = ParkingLot({"small": ["S1"]})
        with self.assertRaises(ParkingError):
            lot.park("C1", "car", 0)

    def test_the_fee_rule_can_be_replaced(self):
        lot = ParkingLot({"medium": ["M1"]},
                         fee=lambda m: 0 if m <= 30 else hourly(m))
        ticket = lot.park("C1", "car", 0)
        self.assertEqual(lot.leave(ticket.number, 30), 0)

    def test_a_failing_fee_rule_keeps_the_ticket(self):
        def broken(minutes):
            raise RuntimeError("no tariff")

        lot = ParkingLot({"medium": ["M1"]}, fee=broken)
        ticket = lot.park("C1", "car", 0)
        with self.assertRaises(RuntimeError):
            lot.leave(ticket.number, 10)
        with self.assertRaises(ParkingError):   # the spot is still taken
            lot.park("C2", "car", 11)

    def test_many_gates_never_share_a_spot(self):
        names = [f"M{i}" for i in range(50)]
        lot = ParkingLot({"medium": names})
        taken = []

        def gate(g):
            for i in range(20):
                try:
                    taken.append(lot.park(f"{g}-{i}", "car", 0).spot)
                except ParkingError:
                    pass

        threads = [threading.Thread(target=gate, args=(g,))
                   for g in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(taken), sorted(names))


if __name__ == "__main__":
    unittest.main()
