import threading

from seat_map import SeatMap


class MovingSeatMap(SeatMap):
    def move(self, name, old, new):
        with self._lock:
            if self._holders.get(old) != name:
                return False
            if new not in self._seats or new in self._holders:
                return False
            del self._holders[old]
            self._holders[new] = name
            return True


if __name__ == "__main__":
    for _ in range(500):
        seats = MovingSeatMap(["A1", "A2"])
        seats.book("Asha", ["A1"])
        go, got = threading.Barrier(2), {}

        def mover():
            go.wait()
            got["move"] = seats.move("Asha", "A1", "A2")

        def buyer():
            go.wait()
            got["buy"] = seats.book("Ben", ["A2"])

        threads = [threading.Thread(target=t) for t in (mover, buyer)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert got["move"] != got["buy"], got
        expected = ({"A2": "Asha"} if got["move"]
                    else {"A1": "Asha", "A2": "Ben"})
        assert seats.snapshot() == expected
    print("500 rounds: exactly one got A2")
