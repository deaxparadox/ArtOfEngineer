import threading
import time
from collections import deque


class SlidingLog:
    """At most `limit` accepted calls in any `seconds`-long stretch."""

    def __init__(self, limit, seconds):
        self.limit, self.seconds = limit, seconds
        self.stamps = deque()

    def allow(self, now):
        while self.stamps and self.stamps[0] <= now - self.seconds:
            self.stamps.popleft()
        if len(self.stamps) == self.limit:
            return False
        self.stamps.append(now)
        return True


class TokenBucket:
    """Bursts up to `capacity`, then `rate` calls per second."""

    def __init__(self, capacity, rate):
        self.capacity, self.rate = capacity, rate
        self.tokens = capacity
        self.updated = None

    def allow(self, now):
        if self.updated is not None:
            earned = (now - self.updated) * self.rate
            self.tokens = min(self.capacity, self.tokens + earned)
        self.updated = now
        if self.tokens < 1 - 1e-9:      # floats: 0.1 ten times < 1
            return False
        self.tokens -= 1
        return True


class RateLimiter:
    """One limiter per client, built by the factory you pass in."""

    def __init__(self, new_limiter, clock=time.monotonic):
        self.new_limiter, self.clock = new_limiter, clock
        self.clients = {}
        self.lock = threading.Lock()

    def allow(self, client):
        with self.lock:
            limiter = self.clients.get(client)
            if limiter is None:
                limiter = self.clients[client] = self.new_limiter()
            return limiter.allow(self.clock())
