import threading

from stm import TVar, atomically

a1, a2 = TVar("asha"), TVar(None)


class CannotMove(Exception):
    pass


def move(tx, source, target):
    buyer = tx.read(source)
    if buyer is None or tx.read(target) is not None:
        raise CannotMove                  # abandons the whole transaction
    tx.write(source, None)
    tx.write(target, buyer)


def elsewhere(action):
    """Commit another transaction in another thread, right now."""
    other = threading.Thread(target=atomically, args=(action,))
    other.start()
    other.join()


def main():
    attempts = []

    def interrupted_move(tx):
        attempts.append(1)
        move(tx, a1, a2)
        if len(attempts) == 1:            # someone takes A2 meanwhile
            elsewhere(lambda other: other.write(a2, "ben"))

    try:
        atomically(interrupted_move)
    except CannotMove:
        print("cannot move after", len(attempts), "attempts")
    print("A1:", a1.value, " A2:", a2.value)


def family_of_two():
    b1, b2, c1, c2 = (TVar("dev"), TVar("eli"),
                      TVar(None), TVar("fay"))

    def both(tx):
        move(tx, b1, c1)
        move(tx, b2, c2)                  # C2 is occupied

    try:
        atomically(both)
    except CannotMove:
        print("family stays:", b1.value, b2.value, "C1:", c1.value)


if __name__ == "__main__":
    main()
    family_of_two()
