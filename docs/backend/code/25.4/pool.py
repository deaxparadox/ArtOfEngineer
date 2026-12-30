import sys
import time
from concurrent.futures import ThreadPoolExecutor


def wait_on_network(_):
    time.sleep(0.05)


def burn_cpu(_):
    total = 0
    for i in range(3_000_000):
        total += i
    return total


def timed(job, jobs, workers):
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(job, range(jobs)))
    return time.perf_counter() - start


if __name__ == "__main__":
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print(f"GIL {'on' if gil else 'off'}")
    for workers in (1, 4, 16):
        print(f"waiting, {workers:>2} workers: "
              f"{timed(wait_on_network, 32, workers):.2f} s")
    for workers in (1, 4):
        print(f"computing, {workers} workers: "
              f"{timed(burn_cpu, 8, workers):.2f} s")
