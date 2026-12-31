from ledger import Ledger, split
from settle import settle

crew = ["asha", "ben", "chen"]
ledger = Ledger()
ledger.add("paint", "asha", split(10000, crew))     # 100 rupees
ledger.add("dinner", "ben", split(4500, ["ben", "chen"]))
print(split(10000, crew))
print(ledger.balances())
transfers = settle(ledger.balances())
print(transfers)
for debtor, creditor, amount in transfers:
    ledger.repay(debtor, creditor, amount)
print(ledger.balances())
