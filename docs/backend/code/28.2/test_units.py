import asyncio
import unittest

from green import booking, run
from switching_points import race, sell_with_await, sell_without_await


class UnitTests(unittest.TestCase):
    def test_only_an_await_lets_the_race_in(self):
        self.assertEqual(len(asyncio.run(race(sell_with_await))), 2)
        self.assertEqual(len(asyncio.run(race(sell_without_await))), 1)

    def test_scheduler_interleaves(self):
        log = []
        run([booking("a", log), booking("b", log)])
        self.assertEqual([line[0] for line in log], list("ababab"))


if __name__ == "__main__":
    unittest.main()
