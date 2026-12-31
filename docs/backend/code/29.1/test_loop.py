import contextlib
import io
import unittest

from miniloop import MiniLoop


class LoopTests(unittest.TestCase):
    def test_soon_before_timers_and_timers_in_due_order(self):
        loop, seen = MiniLoop(), []
        loop.call_later(0.02, seen.append, "late")
        loop.call_later(0.01, seen.append, "early")
        loop.call_soon(seen.append, "now")
        loop.run()
        self.assertEqual(seen, ["now", "early", "late"])

    def test_callback_scheduled_while_running_waits_a_round(self):
        loop, seen = MiniLoop(), []

        def first():
            loop.call_soon(seen.append, "added")
            seen.append("first")

        loop.call_soon(first)
        loop.call_soon(seen.append, "second")
        loop.run()
        self.assertEqual(seen, ["first", "second", "added"])


class BookingTests(unittest.TestCase):
    def test_reply_after_the_deadline_does_not_crash(self):
        import booking
        booking.seats["A2"] = None
        booking.loop.call_soon(booking.book, "chen", "A2", 0.4)
        with contextlib.redirect_stdout(io.StringIO()):
            booking.loop.run()
        self.assertEqual(booking.seats["A2"], "unknown for chen")

if __name__ == "__main__":
    unittest.main()
