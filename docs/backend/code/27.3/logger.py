import sys
import threading
from enum import IntEnum


class Level(IntEnum):
    DEBUG = 10
    INFO = 20
    ERROR = 40


def plain(level, message):
    return f"{level.name} {message}"


class StreamSink:
    def __init__(self, stream, level=Level.DEBUG, fmt=plain):
        self.stream, self.level, self.fmt = stream, level, fmt

    def write(self, level, message):
        self.stream.write(self.fmt(level, message) + "\n")


class FileSink:
    def __init__(self, path, level=Level.DEBUG, fmt=plain):
        self.path, self.level, self.fmt = path, level, fmt

    def write(self, level, message):
        with open(self.path, "a") as file:      # fails here, not earlier
            file.write(self.fmt(level, message) + "\n")


def report(error):
    """Say that a sink failed. Must never raise."""
    try:
        print(f"log sink failed: {error}", file=sys.stderr)
    except Exception:
        pass


class Logger:
    def __init__(self, sinks, level=Level.INFO):
        self.sinks, self.level = list(sinks), level
        self.failures = 0
        self.lock = threading.Lock()

    def log(self, level, message):
        if level < self.level:
            return
        for sink in self.sinks:
            if level < sink.level:
                continue
            try:
                sink.write(level, message)
            except Exception as error:
                with self.lock:
                    self.failures += 1
                report(error)
