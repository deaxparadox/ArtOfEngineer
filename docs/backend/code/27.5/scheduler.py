import heapq
import itertools
from dataclasses import dataclass


@dataclass
class Job:
    name: str
    action: object
    every: float = 0        # 0 means run once
    cancelled: bool = False
    error: Exception = None


class Scheduler:
    def __init__(self):
        self._queue = []                  # (due, order, Job)
        self._order = itertools.count()   # breaks ties in the heap

    def _push(self, due, job):
        heapq.heappush(self._queue, (due, next(self._order), job))

    def at(self, due, name, action, every=0):
        job = Job(name, action, every)
        self._push(due, job)
        return job

    def cancel(self, job):
        job.cancelled = True              # removed when it surfaces

    def next_due(self):
        while self._queue and self._queue[0][2].cancelled:
            heapq.heappop(self._queue)
        return self._queue[0][0] if self._queue else None

    def take_due(self, now):
        """Remove and return (due, job), or None if nothing is due."""
        due = self.next_due()
        if due is None or due > now:
            return None
        due, _, job = heapq.heappop(self._queue)
        return due, job

    def execute(self, job):
        try:
            job.action()
            job.error = None
        except Exception as error:
            job.error = error

    def finish(self, due, job, now):
        """Put a repeating job back, on its original grid."""
        if job.every and not job.cancelled:
            missed = (now - due) // job.every
            later = due + (missed + 1) * job.every
            while later <= now:              # float rounding
                later += job.every
            self._push(later, job)

    def run_due(self, now):
        """Run everything due, earliest first. Return the names."""
        ran = []
        while taken := self.take_due(now):
            due, job = taken
            self.execute(job)
            ran.append(job.name)
            self.finish(due, job, now)
        return ran
