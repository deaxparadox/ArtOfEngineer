import sys
import threading
import time


def typical_delay(busy_threads):
    stop = threading.Event()

    def spin():
        while not stop.is_set():
            pass

    workers = [threading.Thread(target=spin) for _ in range(busy_threads)]
    for w in workers:
        w.start()
    delays = []
    for _ in range(50):
        start = time.perf_counter()
        time.sleep(0.001)
        delays.append(time.perf_counter() - start - 0.001)
    stop.set()
    for w in workers:
        w.join()
    return sorted(delays)[25] * 1000


if __name__ == "__main__":
    print("switch interval:", sys.getswitchinterval(), "s")
    for n in (0, 1, 4):
        print(f"{n} busy threads: woke {typical_delay(n):5.2f} ms late")
