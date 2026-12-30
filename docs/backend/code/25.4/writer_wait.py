import threading
import time

from rwlock import RWLock


def demo(writers_first):
    lock, log = RWLock(writers_first), []

    def writer():
        lock.acquire_write()
        log.append("writer in")
        lock.release_write()

    def second_reader():
        lock.acquire_read()
        log.append("reader 2 in")
        lock.release_read()

    lock.acquire_read()                  # reader 1 is inside
    w = threading.Thread(target=writer)
    w.start()
    while not lock._writers_waiting:     # until the writer queues
        time.sleep(0.01)
    r = threading.Thread(target=second_reader)
    r.start()
    time.sleep(0.2)
    log.append("reader 1 out")
    lock.release_read()
    w.join()
    r.join()
    return log


if __name__ == "__main__":
    for writers_first in (False, True):
        print(f"writers_first={writers_first}")
        for line in demo(writers_first):
            print("  ", line)
