free = {"A1", "A2"}


def can_book(seat):
    return seat in free


def pay_and_book(seat, buyer, sold):
    free.discard(seat)
    sold[seat] = buyer


if __name__ == "__main__":
    sold = {}
    asha_ok = can_book("A1")          # Asha goes off to pay
    ben_ok = can_book("A1")           # so does Ben
    if asha_ok:
        pay_and_book("A1", "asha", sold)
    if ben_ok:
        pay_and_book("A1", "ben", sold)
    print(asha_ok, ben_ok, sold)
