import threading
import time
import unittest

from runner import Runner
from scheduler import Scheduler


class RunnerTests(unittest.TestCase):
    def test_a_job_slower_than_its_period_blocks_nobody(self):
        runner = Runner(Scheduler())
        started, other = threading.Event(), threading.Event()

        def slow():
            started.set()
            time.sleep(0.03)

        runner.after(0, "slow", slow, every=0.01)
        self.assertTrue(started.wait(5))
        runner.after(0, "other", other.set)
        self.assertTrue(other.wait(5))
        runner.stop()
        self.assertFalse(runner.thread.is_alive())


if __name__ == "__main__":
    unittest.main()
