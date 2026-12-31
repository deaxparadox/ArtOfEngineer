import random
import unittest

from exact_exercise import by_weight
from ledger import Ledger, split
from settle import settle


class LedgerTests(unittest.TestCase):
    def test_split_loses_nothing(self):
        for total in range(1, 300):
            for n in range(1, 8):
                shares = split(total, list(range(n))).values()
                self.assertEqual(sum(shares), total)
                self.assertLessEqual(max(shares) - min(shares), 1)

    def test_settling_clears_everyone_in_few_transfers(self):
        rng = random.Random(1)
        for _ in range(2000):
            people = "abcdefg"[:rng.randrange(2, 8)]
            ledger = Ledger()
            for _ in range(rng.randrange(1, 8)):
                ledger.add("x", rng.choice(people),
                           split(rng.randrange(1, 5000),
                                 rng.sample(people, 2)))
            net = ledger.balances()
            self.assertEqual(sum(net.values()), 0)
            transfers = settle(net)
            for debtor, creditor, amount in transfers:
                self.assertGreater(amount, 0)
                net[debtor] += amount
                net[creditor] -= amount
            self.assertFalse(any(net.values()))
            self.assertLessEqual(len(transfers), max(len(people) - 1, 0))

    def test_reversing_and_repaying_clear_balances(self):
        ledger = Ledger()
        ledger.add("x", "a", split(100, ["a", "b"]))
        ledger.reverse(0)
        self.assertEqual(ledger.balances(), {})
        ledger.add("y", "a", {"b": 7})
        ledger.repay("b", "a", 7)
        self.assertEqual(ledger.balances(), {})

    def test_fractions_and_unbalanced_input_are_refused(self):
        with self.assertRaises(ValueError):
            split(10.5, ["a"])
        with self.assertRaises(ValueError):
            Ledger().add("x", "a", {"b": 0.1})
        with self.assertRaises(ValueError):
            settle({"a": 5})

    def test_weighted_shares(self):
        for total in range(1, 60):
            weights = {"x": 0, "a": 2, "b": 1, "c": 3}
            shares = by_weight(total, weights)
            self.assertEqual(sum(shares.values()), total)
            self.assertEqual(shares["x"], 0)
            for person, w in weights.items():
                self.assertLess(abs(shares[person] - total * w / 6), 1)

    def test_bad_splits_are_refused(self):
        for total, people in [(0, ["a"]), (5, []), (5, ["a", "a"])]:
            with self.assertRaises(ValueError):
                split(total, people)


if __name__ == "__main__":
    unittest.main()
