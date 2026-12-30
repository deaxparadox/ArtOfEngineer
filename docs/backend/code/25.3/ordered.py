import threading

from house import House, run


def swap(house, mine, theirs):
    if mine == theirs:
        return "same seat"      # a plain lock would hang
    first, second = sorted([mine, theirs])
    with house.locks[first]:
        house.pause()
        with house.locks[second]:
            a, b = house.owner[mine], house.owner[theirs]
            house.owner[mine], house.owner[theirs] = b, a
            return "swapped"


if __name__ == "__main__":
    meet = threading.Barrier(2, timeout=0.5)

    def pause():
        try:
            meet.wait()
        except threading.BrokenBarrierError:
            pass

    house = House({"A1": "Asha", "A2": "Ben"}, pause=pause)
    print(run(("Asha", lambda: swap(house, "A1", "A2")),
              ("Ben", lambda: swap(house, "A2", "A1"))))
    print(house.owner)
