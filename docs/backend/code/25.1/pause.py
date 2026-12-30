import threading


class MeetHere:
    """Hold a thread until a second one arrives, or give up."""

    def __init__(self):
        self.barrier = threading.Barrier(2, timeout=0.5)

    def __call__(self):
        try:
            self.barrier.wait()
        except threading.BrokenBarrierError:
            pass  # nobody else could get here: carry on alone


def together(*jobs):
    """Run each job on its own thread and return their results."""
    results = [None] * len(jobs)

    def run(i, job):
        results[i] = job()

    threads = [threading.Thread(target=run, args=pair)
               for pair in enumerate(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results
