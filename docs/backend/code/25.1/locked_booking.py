import threading

from pause import MeetHere, together


class SeatMap:
    def __init__(self, pause=lambda: None):
        self._holders = {}
        self._lock = threading.Lock()
        self._pause = pause

    def book(self, seat, name):
        with self._lock:
            if seat in self._holders:
                return False
            self._pause()
            self._holders[seat] = name
            return True


if __name__ == "__main__":
    seats = SeatMap(pause=MeetHere())
    answers = together(lambda: seats.book("A7", "Asha"),
                       lambda: seats.book("A7", "Ben"))
    print("True answers:", answers.count(True))
