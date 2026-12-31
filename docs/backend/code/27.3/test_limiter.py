import random
import threading
import time
import unittest
from collections import deque

from limiter import RateLimiter, SlidingLog, TokenBucket


class LimiterTests(unittest.TestCase):
    def test_sliding_log_never_exceeds_limit_in_any_window(self):
        rng = random.Random(1)
        log, now, accepted = SlidingLog(5, 10), 0, []
        for _ in range(2000):
            now += rng.choice([0, 0, 1, 2, 7])
            if log.allow(now):
                accepted.append(now)
        for t in accepted:
            self.assertLessEqual(
                sum(t - 10 < a <= t for a in accepted), 5)

    def test_bucket_is_bounded_by_capacity_plus_refill(self):
        bucket = TokenBucket(5, 1)
        got = sum(bucket.allow(t // 4) for t in range(400))
        self.assertEqual(got, 5 + 99)

    def test_idle_time_does_not_bank_more_than_capacity(self):
        bucket = TokenBucket(2, 1)
        bucket.allow(0)
        self.assertEqual([bucket.allow(1000) for _ in range(3)],
                         [True, True, False])

    def test_slow_refill_is_on_time(self):
        bucket = TokenBucket(1, 0.1)
        granted = [t for t in range(51) if bucket.allow(t)]
        self.assertEqual(granted, [0, 10, 20, 30, 40, 50])

    def test_threads_share_one_allowance(self):
        class SlowDeque(deque):
            def __len__(self):           # pause between check and append
                n = super().__len__()
                time.sleep(0.01)
                return n

        def new_log():
            log = SlidingLog(5, 60)
            log.stamps = SlowDeque()
            return log

        limiter = RateLimiter(new_log, clock=lambda: 0)
        results = []
        threads = [threading.Thread(
            target=lambda: results.append(limiter.allow("a")))
            for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sum(results), 5)


if __name__ == "__main__":
    unittest.main()
