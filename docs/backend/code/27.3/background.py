import queue
import threading

from logger import report


class BackgroundSink:
    """Hands records to one worker thread; drops them when full."""

    def __init__(self, sink, size=1000):
        self.sink, self.level = sink, sink.level
        self.records = queue.Queue(maxsize=size)
        self.dropped = self.failures = 0
        self.closed = False
        self.lock = threading.Lock()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def write(self, level, message):
        if not self.closed:
            try:
                self.records.put_nowait((level, message))
                return
            except queue.Full:
                pass
        with self.lock:
            self.dropped += 1

    def _run(self):
        while (record := self.records.get()) is not None:
            try:
                self.sink.write(*record)
            except Exception as error:
                self.failures += 1         # only this thread writes it
                report(error)

    def close(self, timeout=5):
        """Write what is queued, then stop. False if the sink is stuck."""
        self.closed = True
        try:
            self.records.put(None, timeout=timeout)
        except queue.Full:
            return False
        self.worker.join(timeout)
        return not self.worker.is_alive()
