import threading

from payment import charge, run_buyers


class Gateway:
    """The card provider accepts only `limit` calls at once."""

    def __init__(self, limit=None):
        self._slots = limit and threading.BoundedSemaphore(limit)
        self._lock = threading.Lock()    # guards the two counters
        self.active = 0
        self.peak = 0

    def _call(self, name):
        with self._lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            charge(name)
        finally:
            with self._lock:
                self.active -= 1

    def pay(self, seat, name):
        if self._slots is None:
            self._call(name)
        else:
            with self._slots:
                self._call(name)


if __name__ == "__main__":
    for limit in (None, 3):
        gateway = Gateway(limit)
        seconds = run_buyers(gateway.pay, count=12)
        print(f"limit {limit}: peak {gateway.peak}, {seconds:.2f} s")

    slots = threading.BoundedSemaphore(3)
    try:
        slots.release()                  # a release with no acquire
    except ValueError as error:
        print(f"{type(error).__name__}: {error}")
