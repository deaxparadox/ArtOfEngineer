import heapq
import itertools
import selectors
import time
from collections import deque


class MiniLoop:
    def __init__(self):
        self.ready = deque()              # callbacks to run now
        self.timers = []                  # heap of (due, order, callback)
        self.order = itertools.count()    # tie-breaker for equal times
        self.selector = selectors.DefaultSelector()

    def call_soon(self, callback, *args):
        self.ready.append((callback, args))

    def call_later(self, delay, callback, *args):
        due = time.monotonic() + delay
        heapq.heappush(self.timers,
                       (due, next(self.order), callback, args))

    def add_reader(self, sock, callback, *args):
        self.selector.register(sock, selectors.EVENT_READ,
                               (callback, args))

    def remove_reader(self, sock):
        self.selector.unregister(sock)

    def run(self):
        while self.ready or self.timers or self.selector.get_map():
            timeout = None                # nothing timed: wait for I/O
            if self.ready:
                timeout = 0
            elif self.timers:
                timeout = max(0, self.timers[0][0] - time.monotonic())
            for key, _ in self.selector.select(timeout):
                self.ready.append(key.data)
            while self.timers and self.timers[0][0] <= time.monotonic():
                _, _, callback, args = heapq.heappop(self.timers)
                self.ready.append((callback, args))
            for _ in range(len(self.ready)):    # only this round's work
                callback, args = self.ready.popleft()
                callback(*args)
