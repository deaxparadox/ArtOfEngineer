import threading
import unittest

from stm import TVar, atomically


class StmTests(unittest.TestCase):
    def test_no_update_is_lost(self):
        sold = TVar(0)

        def sell():
            for _ in range(500):
                atomically(lambda tx: tx.write(sold, tx.read(sold) + 1))

        threads = [threading.Thread(target=sell) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sold.value, 2000)

    def test_error_leaves_nothing_behind(self):
        seat = TVar(None)

        def fail(tx):
            tx.write(seat, "asha")
            raise ValueError

        with self.assertRaises(ValueError):
            atomically(fail)
        self.assertIsNone(seat.value)


if __name__ == "__main__":
    unittest.main()
