import threading


class SeatMap:
    def __init__(self):
        self._holders = {"A1": "Asha", "A2": "Ben"}
        self._lock = threading.Lock()

    def holders(self):
        with self._lock:
            return self._holders          # the dict itself

    def holders_copy(self):
        with self._lock:
            return dict(self._holders)    # a snapshot

    def book(self, seat, name):
        with self._lock:
            if seat in self._holders:
                return False
            self._holders[seat] = name
            return True


def report(seats, read):
    """Loop over the seats while another thread books one."""
    names = []
    try:
        for seat in read():
            if not names:  # after the loop starts, let Cara book
                cara = threading.Thread(
                    target=seats.book, args=("A3", "Cara"))
                cara.start()
                cara.join()
            names.append(seat)
    except RuntimeError as error:
        return f"{type(error).__name__}: {error}"
    return names


if __name__ == "__main__":
    seats = SeatMap()
    print("shared:  ", report(seats, seats.holders))
    seats = SeatMap()
    print("snapshot:", report(seats, seats.holders_copy))
