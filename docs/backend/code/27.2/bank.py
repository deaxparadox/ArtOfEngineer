MAX_TRIES = 3


class FakeBank:
    def __init__(self, pin="1234", balance=1000):
        self.pin, self.balance = pin, balance
        self.wrong = {}          # card -> wrong PINs in a row

    def is_blocked(self, card):
        return self.wrong.get(card, 0) >= MAX_TRIES

    def check_pin(self, card, pin):
        if self.is_blocked(card):
            return False
        if pin == self.pin:
            self.wrong[card] = 0
            return True
        self.wrong[card] = self.wrong.get(card, 0) + 1
        return False

    def debit(self, card, amount):
        if amount > self.balance:
            return False
        self.balance -= amount
        return True
