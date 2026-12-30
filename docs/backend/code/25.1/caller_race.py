import threading

from pause import MeetHere, together


class SeatMap:
    def __init__(self):
        self._holders = {}
        self._lock = threading.Lock()

    def is_free(self, seat):
        with self._lock:
            return seat not in self._holders

    def assign(self, seat, name):
        with self._lock:
            self._holders[seat] = name


seats = SeatMap()
meet = MeetHere()


def buy(name):
    if seats.is_free("A7"):
        meet()
        seats.assign("A7", name)
        return True
    return False


if __name__ == "__main__":
    answers = together(lambda: buy("Asha"), lambda: buy("Ben"))
    print("answers:", answers)
