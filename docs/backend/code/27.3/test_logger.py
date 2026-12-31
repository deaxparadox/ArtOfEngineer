import io
import sys
import unittest

from background import BackgroundSink
from logger import FileSink, Level, Logger, StreamSink


class LoggerTests(unittest.TestCase):
    def test_both_levels_filter(self):
        out = io.StringIO()
        log = Logger([StreamSink(out, Level.ERROR)], level=Level.DEBUG)
        log.log(Level.INFO, "no")
        log.log(Level.ERROR, "yes")
        self.assertEqual(out.getvalue(), "ERROR yes\n")

    def test_a_dead_stderr_does_not_reach_the_caller(self):
        class Full:
            def write(self, *args):
                raise OSError("no space left")

        real, sys.stderr = sys.stderr, Full()
        try:
            log = Logger([FileSink("/no/such/dir/x.log")])
            log.log(Level.ERROR, "boom")
        finally:
            sys.stderr = real
        self.assertEqual(log.failures, 1)

    def test_a_write_after_close_is_counted(self):
        sink = BackgroundSink(StreamSink(io.StringIO()))
        self.assertTrue(sink.close())
        sink.write(Level.INFO, "late")
        self.assertEqual(sink.dropped, 1)

    def test_close_writes_everything_queued_in_order(self):
        out = io.StringIO()
        sink = BackgroundSink(StreamSink(out))
        for n in range(100):
            sink.write(Level.INFO, str(n))
        sink.close()
        self.assertEqual(out.getvalue().split()[1::2],
                         [str(n) for n in range(100)])
        self.assertEqual(sink.dropped, 0)


if __name__ == "__main__":
    unittest.main()
