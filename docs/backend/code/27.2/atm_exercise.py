from atm import ATM, Refused
from bank import FakeBank


class CreditingBank(FakeBank):
    def credit(self, card, amount):
        self.balance += amount


class CarefulATM(ATM):
    def __init__(self, bank, notes, dispense):
        super().__init__(bank, notes)
        self.dispense = dispense        # raises OSError if nothing came out
        self.out_of_service = False

    def withdraw(self, amount):
        if self.out_of_service:
            raise Refused("out of service")
        before = dict(self.notes)
        chosen = super().withdraw(amount)
        try:
            self.dispense(chosen)
        except OSError:
            self.notes, self.out_of_service = before, True
            self.bank.credit(self.card, amount)   # may itself fail
            raise Refused("dispenser failed, you were not charged")
        return chosen


def jam(notes):
    raise OSError("jam")


if __name__ == "__main__":
    bank = CreditingBank()
    atm = CarefulATM(bank, {500: 2}, jam)
    atm.insert("card-1")
    atm.enter_pin("1234")
    for _ in range(2):
        try:
            atm.withdraw(500)
        except Refused as error:
            print(error)
    print(bank.balance, atm.notes)
