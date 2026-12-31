import threading
import unittest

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


if __name__ == "__main__":
    unittest.main()
