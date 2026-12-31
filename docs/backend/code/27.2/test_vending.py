import unittest

from vending import Refused, VendingMachine


def machine(coins=()):
    return VendingMachine({"x": 1}, {"x": 15}, dict(coins))


class VendingTests(unittest.TestCase):
    def test_a_jam_keeps_the_credit(self):
        m = machine({5: 1})
        m.insert(20)
        m.choose("x")
        m.jammed()
        self.assertEqual(m.refund(), {20: 1})
        self.assertEqual((m.stock["x"], m.coins), (1, {5: 1}))

    def test_money_is_conserved(self):
        m = machine({5: 1})
        m.insert(20)
        m.choose("x")
        change = m.dropped()
        self.assertEqual(change, {5: 1})
        self.assertEqual(m.coins.total(), 1)
        self.assertEqual(sum(v * n for v, n in m.coins.items()), 20)
        with self.assertRaises(Refused):
            m.choose("x")

    def test_no_change_no_sale(self):
        m = machine()
        m.insert(20)
        with self.assertRaises(Refused):
            m.choose("x")
        self.assertEqual(m.refund(), {20: 1})


if __name__ == "__main__":
    unittest.main()
