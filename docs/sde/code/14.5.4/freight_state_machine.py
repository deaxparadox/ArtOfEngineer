from collections import Counter

from hypothesis import settings, strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test


class FreightBook:
    def __init__(self):
        self.available = 4
        self.reservations = {}
        self.charges = []
        self.ledger = []

    def reserve(self, order, quantity):
        if order in self.reservations:
            return self.reservations[order] == quantity
        if quantity > self.available:
            return False
        self.available -= quantity
        self.reservations[order] = quantity
        return True

    def release(self, order):
        self.available += self.reservations.pop(order, 0)

    def charge(self, order):
        if order not in self.reservations or any(key == order for key, _ in self.charges):
            return
        cents = self.reservations[order] * 250
        self.charges.append((order, cents))
        self.ledger.extend([(order, "USD", "receivable", cents),
                            (order, "USD", "freight_revenue", -cents)])


orders = st.sampled_from([("alpha", "A1"), ("alpha", "A2"), ("beta", "A1")])


class FreightRules(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.book = FreightBook()
        self.active = {}
        self.expected_charges = {}

    @rule(order=orders, quantity=st.integers(min_value=1, max_value=5))
    def reserve(self, order, quantity):
        if order in self.active:
            allowed = self.active[order] == quantity
        else:
            allowed = sum(self.active.values()) + quantity <= 4
        assert self.book.reserve(order, quantity) == allowed
        if allowed:
            self.active[order] = quantity

    @rule(order=orders)
    def release(self, order):
        self.book.release(order)
        self.active.pop(order, None)

    @rule(order=orders)
    def charge_or_retry(self, order):
        self.book.charge(order)
        if order in self.active:
            self.expected_charges.setdefault(order, self.active[order] * 250)

    @invariant()
    def capacity_and_charges(self):
        assert self.book.available == 4 - sum(self.active.values()) >= 0
        assert self.book.reservations == self.active
        assert Counter(self.book.charges) == Counter(self.expected_charges.items())

    @invariant()
    def each_entry_balances_and_uses_the_right_accounts(self):
        totals = Counter()
        for order, currency, _, cents in self.book.ledger:
            totals[order, currency] += cents
        assert all(total == 0 for total in totals.values())
        expected = [(order, "USD", account, cents * sign)
                    for order, cents in self.expected_charges.items()
                    for account, sign in (("receivable", 1), ("freight_revenue", -1))]
        assert Counter(self.book.ledger) == Counter(expected)


if __name__ == "__main__":
    run_state_machine_as_test(
        FreightRules, settings=settings(max_examples=60, stateful_step_count=20,
                                        derandomize=True, database=None, deadline=None),
    )
    print("Generated inventory, charge, and balanced-ledger sequences passed.")
