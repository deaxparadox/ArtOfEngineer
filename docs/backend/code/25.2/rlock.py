import threading


class SeatMap:
    def __init__(self, lock):
        self._owner = {}
        self._lock = lock

    def book(self, seat, name):
        with self._lock:
            if seat in self._owner:
                return False
            self._owner[seat] = name
            return True

    def book_pair(self, first, second, name):
        # a timeout instead of "with", so the demo cannot hang
        if not self._lock.acquire(timeout=0.5):
            return "stuck"
        try:
            if first in self._owner or second in self._owner:
                return False
            if not self._lock.acquire(timeout=0.5):
                return "stuck on its own lock"
            try:
                self._owner[first] = name
                self._owner[second] = name
            finally:
                self._lock.release()
            return True
        finally:
            self._lock.release()


if __name__ == "__main__":
    for lock in (threading.Lock(), threading.RLock()):
        result = SeatMap(lock).book_pair("A1", "A2", "Asha")
        print(f"{type(lock).__name__}: {result}")
