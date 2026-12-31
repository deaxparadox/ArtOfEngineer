from move import elsewhere
from stm import TVar, atomically

seat = TVar(None)
price = TVar(10)
charges = []


def buy(tx):
    amount = tx.read(price)
    if tx.read(seat) is not None:
        return False
    charges.append(amount)                # cannot be undone
    if len(charges) == 1:                 # the price changes meanwhile
        elsewhere(lambda other: other.write(price, 12))
    tx.write(seat, "asha")
    return True


if __name__ == "__main__":
    atomically(buy)
    print("card charged:", charges)
