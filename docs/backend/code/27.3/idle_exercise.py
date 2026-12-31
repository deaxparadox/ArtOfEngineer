from limiter import RateLimiter, TokenBucket


class SweepingLimiter(RateLimiter):
    def sweep(self):
        """Forget clients whose bucket would be full again by now."""
        with self.lock:
            now = self.clock()
            for client, b in list(self.clients.items()):
                if b.tokens + (now - b.updated) * b.rate >= b.capacity:
                    del self.clients[client]


if __name__ == "__main__":
    now = 0
    limiter = SweepingLimiter(lambda: TokenBucket(2, 1), lambda: now)
    limiter.allow("asha")
    limiter.allow("ben")
    limiter.allow("ben")
    now = 1
    limiter.sweep()
    print(list(limiter.clients))
