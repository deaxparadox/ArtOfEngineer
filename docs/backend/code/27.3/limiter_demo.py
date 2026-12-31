from limiter import RateLimiter, SlidingLog, TokenBucket

times = [58, 59, 59, 60, 60, 61, 118, 119]
log = SlidingLog(limit=3, seconds=60)
print([log.allow(t) for t in times])

bucket = TokenBucket(capacity=3, rate=0.5)
print([bucket.allow(t) for t in [0, 0, 0, 0, 1, 2]])
print([bucket.allow(10) for _ in range(4)])     # after a quiet spell

now = 0
shared = RateLimiter(lambda: TokenBucket(1, 1), clock=lambda: now)
print(shared.allow("asha"), shared.allow("asha"), shared.allow("ben"))
