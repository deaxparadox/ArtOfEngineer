from settle import settle

balances = {"a": 6, "b": 4, "c": -4, "d": -3, "e": -3}
for transfer in settle(balances):
    print(transfer)
by_hand = [("c", "b", 4), ("d", "a", 3), ("e", "a", 3)]
print(len(settle(balances)), "transfers, by hand", len(by_hand))
