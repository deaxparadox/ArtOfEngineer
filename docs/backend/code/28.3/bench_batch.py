import queue
import threading
import time

ITEMS = 1_000_000


def hand_over(batch):
    """Send ITEMS numbers to another thread, `batch` at a time."""
    inbox = queue.Queue(maxsize=1000)

    def consume():
        while (chunk := inbox.get()) is not None:
            for _ in chunk:
                pass

    worker = threading.Thread(target=consume)
    worker.start()
    start = time.perf_counter()
    for first in range(0, ITEMS, batch):
        inbox.put(range(first, min(first + batch, ITEMS)))
    inbox.put(None)
    worker.join()
    return time.perf_counter() - start


if __name__ == "__main__":
    for batch in (1, 1000):
        print(f"batch of {batch:4}: {hand_over(batch):.2f}s")
