from enum import Enum

from cash import pick_notes

MAX_AMOUNT = 20_000       # per withdrawal


class State(Enum):
    IDLE = "idle"
    CARD_IN = "card in"
    AUTHORISED = "authorised"


class Refused(Exception):
    pass


class ATM:
    def __init__(self, bank, notes):
        self.bank = bank
        self.notes = dict(notes)
        self._reset()

    def _reset(self):
        self.state, self.card = State.IDLE, None

    def _require(self, state):
        if self.state is not state:
            raise Refused(f"not possible while {self.state.value}")

    def insert(self, card):
        self._require(State.IDLE)
        self.card, self.state = card, State.CARD_IN

    def enter_pin(self, pin):
        self._require(State.CARD_IN)
        if self.bank.check_pin(self.card, pin):
            self.state = State.AUTHORISED
            return True
        if self.bank.is_blocked(self.card):
            self._reset()
        return False

    def withdraw(self, amount):
        self._require(State.AUTHORISED)
        if not 0 < amount <= MAX_AMOUNT:
            raise Refused(f"enter 1 to {MAX_AMOUNT}")
        chosen = pick_notes(amount, self.notes)
        if chosen is None:
            raise Refused("cannot make that amount")
        if not self.bank.debit(self.card, amount):
            raise Refused("not enough money in the account")
        for value, count in chosen.items():
            self.notes[value] -= count
        return chosen

    def eject(self):
        self._reset()
