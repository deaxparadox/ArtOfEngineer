import threading
import unittest

from move import CannotMove, move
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


    def test_one_failed_move_abandons_both(self):
        a, b, c, d = TVar("x"), TVar("y"), TVar(None), TVar("z")

        def both(tx):
            move(tx, a, c)
            move(tx, b, d)

        with self.assertRaises(CannotMove):
            atomically(both)
        self.assertEqual((a.value, c.value), ("x", None))

if __name__ == "__main__":
    unittest.main()
