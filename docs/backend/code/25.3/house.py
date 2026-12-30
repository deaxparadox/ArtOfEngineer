import threading


class House:
    """One lock per seat."""

    def __init__(self, owners, pause=lambda: None):
        self.owner = dict(owners)
        self.locks = {seat: threading.Lock() for seat in owners}
        self.pause = pause


def run(*jobs):
    """Run jobs on named threads; return their results by name."""
    results = {}

    def call(name, job):
        results[name] = job()

    threads = [threading.Thread(target=call, args=pair, name=pair[0])
               for pair in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return dict(sorted(results.items()))
