import multiprocessing

from db import owners, reset
from seat_store import SeatStore

PAIRS = [["A1", "A2"], ["A3", "A2"]]


def buyer(i, go, wins):
    go.wait()
    if SeatStore().book(f"b{i}", PAIRS[i % 2]):
        wins.put(i)


if __name__ == "__main__":
    for _ in range(20):
        reset("A1", "A2", "A3")
        go = multiprocessing.Barrier(8)
        wins = multiprocessing.Queue()
        procs = [multiprocessing.Process(
            target=buyer, args=(i, go, wins)) for i in range(8)]
        for p in procs:
            p.start()
        for p in procs:
            p.join()
            assert p.exitcode == 0
        winner = wins.get()
        assert wins.empty()
        sold = {s: o for s, o in owners().items() if o}
        assert sold == {s: f"b{winner}" for s in PAIRS[winner % 2]}
    print("20 rounds, 8 processes: one winner, both seats")

    reset("A1", "A2")
    store = SeatStore()
    print("first try:", store.book("req-1", ["A1", "A2"]))
    print("retry:    ", store.book("req-1", ["A2", "A1"]))
    print("someone:  ", store.book("req-2", ["A1"]))
    print("no seat:  ", store.book("req-3", ["Z9"]))
