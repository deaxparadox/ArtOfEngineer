import threading
import time
from collections import deque


class Buffer:
    def __init__(self, recheck):
        self.items = deque()
        self.changed = threading.Condition()
        self.recheck = recheck
        self.waiting = 0

    def take(self):
        with self.changed:
            if self.recheck:
                while not self.items:    # look again after waking
                    self._sleep()
            elif not self.items:         # look once: the bug
                self._sleep()
            return self.items.popleft()

    def _sleep(self):
        self.waiting += 1
        self.changed.wait()              # releases the lock
        self.waiting -= 1

    def put(self, item):
        with self.changed:
            self.items.append(item)
            self.changed.notify_all()    # wake every waiter


def demo(recheck):
    buffer, got = Buffer(recheck), []

    def consume():
        try:
            got.append(buffer.take())
        except IndexError as error:
            got.append(f"{type(error).__name__}")

    clerks = [threading.Thread(target=consume) for _ in range(2)]
    for c in clerks:
        c.start()
    while buffer.waiting < 2:            # until both are asleep
        time.sleep(0.01)
    buffer.put("Asha")                   # one item, two sleepers
    time.sleep(0.2)
    first = sorted(got)
    buffer.put("Ben")
    for c in clerks:
        c.join()
    return first, sorted(got)


if __name__ == "__main__":
    for recheck in (False, True):
        first, final = demo(recheck)
        label = "while" if recheck else "if   "
        print(f"{label} after one item: {first}")
        print(f"{label} after two:      {final}")
