import threading

from stm import TVar, atomically

a1, a2 = TVar("asha"), TVar(None)


def move(tx, source, target):
    buyer = tx.read(source)
    if buyer is None or tx.read(target) is not None:
        return False
    tx.write(source, None)
    tx.write(target, buyer)
    return True


def elsewhere(action):
    """Commit another transaction in another thread, right now."""
    other = threading.Thread(target=atomically, args=(action,))
    other.start()
    other.join()


if __name__ == "__main__":
    attempts = []

    def interrupted_move(tx):
        attempts.append(1)
        moved = move(tx, a1, a2)
        if len(attempts) == 1:            # someone takes A2 meanwhile
            elsewhere(lambda other: other.write(a2, "ben"))
        return moved

    print("moved:", atomically(interrupted_move))
    print("attempts:", len(attempts))
    print("A1:", a1.value, " A2:", a2.value)
