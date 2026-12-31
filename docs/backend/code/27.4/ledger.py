from collections import defaultdict


def split(total, people):
    """Whole paise, differing by at most 1, adding up to total."""
    if type(total) is not int or total <= 0:
        raise ValueError("total must be a positive whole number")
    if not people or len(set(people)) != len(people):
        raise ValueError("need distinct people")
    share, extra = divmod(total, len(people))
    return {p: share + (i < extra) for i, p in enumerate(people)}


class Ledger:
    def __init__(self):
        self.entries = []        # (description, payer, {person: owed})

    def add(self, what, payer, shares):
        if any(type(v) is not int for v in shares.values()):
            raise ValueError("amounts are whole paise")
        self.entries.append((what, payer, dict(shares)))

    def reverse(self, index):
        """Cancel a wrong entry by adding its opposite."""
        what, payer, shares = self.entries[index]
        self.add("undo " + what, payer,
                 {person: -owed for person, owed in shares.items()})

    def repay(self, debtor, creditor, amount):
        """A debtor handing money over is an entry too."""
        self.add("repayment", debtor, {creditor: amount})

    def balances(self):
        """Positive: the group owes you. Negative: you owe."""
        net = defaultdict(int)
        for _, payer, shares in self.entries:
            net[payer] += sum(shares.values())
            for person, owed in shares.items():
                net[person] -= owed
        return {p: v for p, v in sorted(net.items()) if v}
