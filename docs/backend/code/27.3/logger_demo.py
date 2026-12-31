import sys

from logger import FileSink, Level, Logger, StreamSink


class BrokenSink:
    level = Level.DEBUG

    def write(self, level, message):
        raise OSError("disk full")


sys.stderr = sys.stdout
log = Logger([BrokenSink(), StreamSink(sys.stdout, Level.ERROR),
              StreamSink(sys.stdout)])
log.log(Level.DEBUG, "seat map loaded")
log.log(Level.INFO, "selling A1")
log.log(Level.ERROR, "card declined")
print(log.failures)

mistyped = Logger([FileSink("/no/such/dir/theatre.log")])
mistyped.log(Level.INFO, "selling A2")
print("sale goes on,", mistyped.failures, "failure")
