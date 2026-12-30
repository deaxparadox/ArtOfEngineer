import threading
import time

CARD_DELAY = 0.05                       # a pretend card network


def charge(name):
    time.sleep(CARD_DELAY)


def run_buyers(book, count=8):
    """Each buyer wants a different seat. Return elapsed seconds."""
    threads = [threading.Thread(target=book, args=(f"A{i}", f"b{i}"))
               for i in range(count)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.perf_counter() - start
