import threading


class SeatMap:
    """Seat ownership for one show. Safe to share between threads."""

    def __init__(self, seats):
        self._seats = frozenset(seats)   # never changes
        self._holders = {}               # guarded by _lock
        self._lock = threading.Lock()

    def book(self, name, seats):
        """Book every seat in seats, or none of them."""
        wanted = tuple(seats)            # read the caller's list once
        with self._lock:
            if not self._seats.issuperset(wanted):
                return False
            if any(seat in self._holders for seat in wanted):
                return False
            for seat in wanted:
                self._holders[seat] = name
            return True

    def snapshot(self):
        with self._lock:
            return dict(self._holders)


if __name__ == "__main__":
    for round_number in range(200):
        seats = SeatMap(["A1", "A2", "A3"])
        go = threading.Barrier(8)
        wins = {}

        def buy(name, wanted):
            go.wait()
            if seats.book(name, wanted):
                wins[name] = wanted

        jobs = [(f"b{i}", [["A1", "A2"], ["A2", "A3"]][i % 2])
                for i in range(8)]
        threads = [threading.Thread(target=buy, args=j) for j in jobs]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        sold = seats.snapshot()
        assert len(wins) == 1, wins
        (winner, wanted), = wins.items()
        assert sold == {seat: winner for seat in wanted}, sold
    print("200 rounds: one winner each, both seats or neither")
