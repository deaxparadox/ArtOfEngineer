import threading
from types import MappingProxyType

from pause import MeetHere, together


class SeatMap:
    def __init__(self, pause=lambda: None):
        self._holders = MappingProxyType({})
        self._write_lock = threading.Lock()
        self._pause = pause

    def snapshot(self):
        return self._holders             # no lock needed

    def book(self, seat, name):
        with self._write_lock:
            old = self._holders
            if seat in old:
                return False
            self._pause()
            self._holders = MappingProxyType({**old, seat: name})
            return True


class NoWriteLock(SeatMap):
    def book(self, seat, name):
        old = self._holders
        if seat in old:
            return False
        self._pause()
        self._holders = MappingProxyType({**old, seat: name})
        return True


def run(cls):
    seats = cls(pause=MeetHere())
    answers = together(lambda: seats.book("A1", "Asha"),
                       lambda: seats.book("B2", "Ben"))
    print(f"{cls.__name__}: {answers.count(True)} True answers, "
          f"{len(seats.snapshot())} seats stored")


if __name__ == "__main__":
    before = SeatMap()
    view = before.snapshot()
    before.book("A1", "Asha")
    print("old snapshot:", dict(view))
    print("new snapshot:", dict(before.snapshot()))
    run(NoWriteLock)
    run(SeatMap)
