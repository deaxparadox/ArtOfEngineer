import itertools
import unittest

from atm import ATM, Refused, State
from bank import FakeBank
from cash import pick_notes


class CashTests(unittest.TestCase):
    def test_finds_an_answer_whenever_one_exists(self):
        for counts in itertools.product(range(4), repeat=3):
            notes = dict(zip((500, 200, 100), counts))
            possible = {
                sum(v * n for v, n in zip((500, 200, 100), use))
                for use in itertools.product(
                    *(range(c + 1) for c in counts))}
            for amount in range(100, 2500, 100):
                got = pick_notes(amount, notes)
                self.assertEqual(got is not None, amount in possible)
                if got:
                    self.assertEqual(
                        sum(v * n for v, n in got.items()), amount)
                    self.assertTrue(
                        all(n <= notes[v] for v, n in got.items()))


class ATMTests(unittest.TestCase):
    def test_three_wrong_pins_block_the_card(self):
        bank = FakeBank()
        atm = ATM(bank, {100: 1})
        atm.insert("c")
        for _ in range(3):
            self.assertFalse(atm.enter_pin("0"))
        self.assertIs(atm.state, State.IDLE)
        atm.insert("c")
        self.assertFalse(atm.enter_pin("1234"))

    def test_ejecting_does_not_reset_the_count(self):
        atm = ATM(FakeBank(), {100: 1})
        for _ in range(3):
            atm.insert("c")
            atm.enter_pin("0")
            atm.eject()
        atm.insert("c")
        self.assertFalse(atm.enter_pin("1234"))

    def test_a_refusal_moves_no_money(self):
        bank = FakeBank(balance=100)
        atm = ATM(bank, {200: 1})
        atm.insert("c")
        atm.enter_pin("1234")
        with self.assertRaises(Refused):
            atm.withdraw(200)
        self.assertEqual((bank.balance, atm.notes), (100, {200: 1}))


if __name__ == "__main__":
    unittest.main()
