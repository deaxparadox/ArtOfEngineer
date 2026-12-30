import threading

from payment import charge, run_buyers


class Slow:
    """The whole sale happens under one lock."""

    def __init__(self):
        self._owner = {}
        self._lock = threading.Lock()

    def buy(self, seat, name):
        with self._lock:
            if seat in self._owner:
                return False
            charge(name)
            self._owner[seat] = name
            return True


class Held(Slow):
    """Lock to claim, pay outside, lock to confirm."""

    def buy(self, seat, name):
        with self._lock:
            if seat in self._owner:
                return False
            self._owner[seat] = ("held", name)
        try:
            charge(name)
        except Exception:
            with self._lock:
                del self._owner[seat]
            raise
        with self._lock:
            self._owner[seat] = name
        return True


if __name__ == "__main__":
    for cls in (Slow, Held):
        print(f"{cls.__name__}: {run_buyers(cls().buy):.2f} s")
