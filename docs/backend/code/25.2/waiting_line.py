import queue
import threading
from collections import deque


def take(line, meet):
    """Check, then take: two calls on a thread-safe container."""
    if line:
        meet()
        return line.popleft()
    return None


def take_from_queue(line):
    try:
        return line.get_nowait()         # one call that does both
    except queue.Empty:
        return None


def two_clerks(job):
    results = []

    def run():
        try:
            results.append(job())
        except IndexError as error:
            results.append(f"{type(error).__name__}: {error}")

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return sorted(results, key=str)


if __name__ == "__main__":
    meet = threading.Barrier(2, timeout=2).wait
    line = deque(["Asha"])
    print("deque:", two_clerks(lambda: take(line, meet)))
    line = queue.Queue()
    line.put("Asha")
    print("queue:", two_clerks(lambda: take_from_queue(line)))
