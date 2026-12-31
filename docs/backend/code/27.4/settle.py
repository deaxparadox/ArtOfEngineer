import heapq


def settle(balances):
    """Transfers (from, to, amount) that bring every balance to 0."""
    if sum(balances.values()) != 0:
        raise ValueError("balances must add up to zero")
    owes = [(v, p) for p, v in balances.items() if v < 0]
    owed = [(-v, p) for p, v in balances.items() if v > 0]
    heapq.heapify(owes)
    heapq.heapify(owed)
    transfers = []
    while owes:
        debt, debtor = heapq.heappop(owes)       # most negative
        credit, creditor = heapq.heappop(owed)   # largest owed
        amount = min(-debt, -credit)
        transfers.append((debtor, creditor, amount))
        if debt + amount:
            heapq.heappush(owes, (debt + amount, debtor))
        if credit + amount:
            heapq.heappush(owed, (credit + amount, creditor))
    return transfers
