import threading


class SeatMap:
    def __init__(self, pause=lambda: None):
        self._holders = {"A7": "Asha"}
        self._lock = threading.Lock()
        self._pause = pause

    def book(self, seat, name):
        with self._lock:
            if seat in self._holders:
                return False
            self._holders[seat] = name
            return True

    def cancel(self, seat, name):
        if self._holders.get(seat) != name:
            return False
        self._pause()
        with self._lock:
            del self._holders[seat]
        return True


class Fixed(SeatMap):
    def cancel(self, seat, name):
        with self._lock:
            if self._holders.get(seat) != name:
                return False
            self._pause()
            del self._holders[seat]
            return True


def replay(cls):
    """Asha double-clicks cancel; Ben is waiting for A7."""
    second = []

    def rest_of_world():
        seats.cancel("A7", "Asha")
        seats.book("A7", "Ben")

    def pause():
        if not second:              # only the first click pauses
            second.append(threading.Thread(target=rest_of_world))
            second[0].start()
            second[0].join(0.5)     # gives up if the lock blocks it

    seats = cls(pause)
    seats.cancel("A7", "Asha")
    second[0].join()
    print(f"{cls.__name__}: A7 ->", seats._holders.get("A7", "free"))


if __name__ == "__main__":
    replay(SeatMap)
    replay(Fixed)
