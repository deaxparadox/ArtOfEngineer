import threading
import time


class Runner:
    """A thread that sleeps until the next job, or a change."""

    def __init__(self, scheduler, clock=time.monotonic):
        self.scheduler, self.clock = scheduler, clock
        self.changed = threading.Condition()
        self.stopped = False
        self.thread = threading.Thread(target=self._loop)
        self.thread.start()

    def after(self, delay, name, action, every=0):
        with self.changed:
            job = self.scheduler.at(
                self.clock() + delay, name, action, every)
            self.changed.notify()
            return job

    def _loop(self):
        while True:
            with self.changed:
                taken = None
                while not self.stopped and taken is None:
                    taken = self.scheduler.take_due(self.clock())
                    if taken is None:
                        due = self.scheduler.next_due()
                        self.changed.wait(
                            None if due is None else due - self.clock())
                if self.stopped:
                    return
            due, job = taken
            self.scheduler.execute(job)          # without the lock
            with self.changed:
                self.scheduler.finish(due, job, self.clock())

    def stop(self):
        with self.changed:
            self.stopped = True
            self.changed.notify()
        self.thread.join()
