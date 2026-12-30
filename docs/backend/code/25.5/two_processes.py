import multiprocessing
import threading


class SeatMap:
    def __init__(self):
        self.lock = threading.Lock()         # one per object
        self.owner = {}

    def book(self, seat, name):
        with self.lock:
            return self.owner.setdefault(seat, name) == name


def server(name, answers):
    seats = SeatMap()                        # each process: its own
    answers.put((name, seats.book("A7", name)))


if __name__ == "__main__":
    answers = multiprocessing.Queue()
    procs = [multiprocessing.Process(target=server, args=(n, answers))
             for n in ("Asha", "Ben")]
    for p in procs:
        p.start()
    print(sorted(answers.get() for _ in procs))
    for p in procs:
        p.join()
