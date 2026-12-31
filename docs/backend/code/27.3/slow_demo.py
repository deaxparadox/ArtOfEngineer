import threading

from background import BackgroundSink
from logger import Level


class StuckSink:
    level = Level.DEBUG

    def __init__(self):
        self.started, self.release = threading.Event(), threading.Event()
        self.written = []

    def write(self, level, message):
        self.started.set()
        self.release.wait()
        self.written.append(message)


if __name__ == "__main__":
    stuck = StuckSink()
    sink = BackgroundSink(stuck, size=2)
    sink.write(Level.INFO, "1")
    stuck.started.wait()                 # the worker is now stuck on "1"
    for message in "2345":
        sink.write(Level.INFO, message)  # none of these blocks
    print("dropped", sink.dropped)
    stuck.release.set()
    sink.close()
    print(stuck.written)
