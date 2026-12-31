import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from work import render_ticket


def timed(label, run):
    start = time.perf_counter()
    run()
    print(f"{label:11} {time.perf_counter() - start:.2f}s")


def pooled(pool_type):
    with pool_type(4) as pool:
        list(pool.map(render_job, range(8)))


def render_job(_):
    render_ticket()


if __name__ == "__main__":
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print("GIL", "on" if gil else "off")
    timed("one by one", lambda: [render_job(i) for i in range(8)])
    timed("threads", lambda: pooled(ThreadPoolExecutor))
    timed("processes", lambda: pooled(ProcessPoolExecutor))
