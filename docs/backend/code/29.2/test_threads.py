import threading
import unittest

import race
import two_seats

from waiting import Seats


class SeatsTests(unittest.TestCase):
    def test_each_seat_is_handed_out_once(self):
        seats = Seats(range(100))
        got = []

        def buyer():
            seat = seats.take(timeout=0.1)
            got.append(seat)

        threads = [threading.Thread(target=buyer) for _ in range(120)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(s for s in got if s is not None),
                         list(range(100)))
        self.assertEqual(got.count(None), 20)


class RaceAndDeadlockTests(unittest.TestCase):
    def test_race_sells_twice_and_lock_sells_once(self):
        race.run(race.book_unsafe, threading.Barrier(2))
        self.assertEqual(len(race.sold), 2)
        race.seats["A1"] = None
        race.sold.clear()
        race.run(race.book_safe)
        self.assertEqual(len(race.sold), 1)

    def test_only_opposite_orders_get_stuck(self):
        stuck = two_seats.run(list)
        self.assertTrue(all("stuck" in v for v in stuck.values()))
        self.assertEqual(set(two_seats.run(sorted).values()),
                         {"got both"})

if __name__ == "__main__":
    unittest.main()
