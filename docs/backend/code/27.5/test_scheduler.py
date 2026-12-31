import unittest

from scheduler import Scheduler


class SchedulerTests(unittest.TestCase):
    def test_due_order_and_ties(self):
        s = Scheduler()
        for due, name in [(5, "b"), (1, "a"), (5, "c")]:
            s.at(due, name, lambda: None)
        self.assertEqual(s.run_due(5), ["a", "b", "c"])

    def test_missed_repeats_run_once_and_stay_on_the_grid(self):
        s = Scheduler()
        s.at(10, "beat", lambda: None, every=10)
        self.assertEqual(s.run_due(55), ["beat"])
        self.assertEqual(s.next_due(), 60)

    def test_a_job_can_cancel_itself(self):
        s = Scheduler()
        job = s.at(1, "once", lambda: s.cancel(job), every=1)
        s.run_due(1)
        self.assertIsNone(s.next_due())


if __name__ == "__main__":
    unittest.main()
