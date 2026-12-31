from collections import Counter
from enum import Enum

from cash import pick_notes

COINS = (1, 2, 5, 10, 20)


class State(Enum):
    TAKING_MONEY = "taking money"
    DISPENSING = "dispensing"


class Refused(Exception):
    pass


def value(coins):
    """Worth of a {coin: count} collection."""
    return sum(coin * count for coin, count in coins.items())


class VendingMachine:
    def __init__(self, stock, prices, coins):
        self.stock = Counter(stock)
        self.prices = dict(prices)
        self.coins = Counter(coins)     # coin value -> how many held
        self.paid = Counter()           # inserted, not yet spent
        self.state = State.TAKING_MONEY
        self._sale = None

    def _require(self, state):
        if self.state is not state:
            raise Refused(f"busy: {self.state.value}")

    def insert(self, coin):
        self._require(State.TAKING_MONEY)
        if coin not in COINS:
            raise Refused(f"coin {coin} is not accepted")
        self.paid[coin] += 1

    def refund(self):
        self._require(State.TAKING_MONEY)
        back, self.paid = self.paid, Counter()
        return dict(back)

    def choose(self, slot):
        self._require(State.TAKING_MONEY)
        if self.stock[slot] == 0:
            raise Refused(f"{slot} is sold out")
        short = self.prices[slot] - value(self.paid)
        if short > 0:
            raise Refused(f"insert {short} more")
        change = pick_notes(-short, self.coins + self.paid)
        if change is None:
            raise Refused("no change: use exact money")
        self._sale = (slot, change)
        self.state = State.DISPENSING

    def dropped(self):
        """The sensor saw the item fall: the sale is now real."""
        self._require(State.DISPENSING)
        slot, change = self._sale
        self.stock[slot] -= 1
        self.coins += self.paid
        self.coins -= Counter(change)
        self.paid, self._sale = Counter(), None
        self.state = State.TAKING_MONEY
        return change

    def jammed(self):
        """Nothing fell. The buyer still has their credit."""
        self._require(State.DISPENSING)
        self._sale = None
        self.state = State.TAKING_MONEY
