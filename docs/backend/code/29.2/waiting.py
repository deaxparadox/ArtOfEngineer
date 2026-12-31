import threading


class Seats:
    def __init__(self, free):
        self.free = set(free)
        self.changed = threading.Condition()

    def take(self, timeout):
        with self.changed:
            if not self.changed.wait_for(lambda: self.free, timeout):
                return None                  # nothing came free
            return self.free.pop()

    def release(self, seat):
        with self.changed:
            self.free.add(seat)
            self.changed.notify()


if __name__ == "__main__":
    seats = Seats([])                        # sold out
    waiter = threading.Thread(
        target=lambda: print("chen got", seats.take(timeout=5)))
    waiter.start()
    seats.release("A1")                      # a hold expires
    waiter.join()
    print("dana got", seats.take(timeout=0.1))
