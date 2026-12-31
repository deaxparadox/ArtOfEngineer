import asyncio
import multiprocessing
import threading
import time
import tracemalloc


def resident_kib():
    with open("/proc/self/status") as status:
        for line in status:
            if line.startswith("VmRSS"):
                return int(line.split()[1])


def per_thread(n=1000):
    release = threading.Event()
    before = resident_kib()
    threads = [threading.Thread(target=release.wait) for _ in range(n)]
    for t in threads:
        t.start()
    used = resident_kib() - before
    release.set()
    for t in threads:
        t.join()
    return used / n


def proportional_kib(pid):
    """Memory used by one process, shared pages split between users."""
    with open(f"/proc/{pid}/smaps_rollup") as rollup:
        for line in rollup:
            if line.startswith("Pss:"):
                return int(line.split()[1])


def per_process(n=20):
    release = multiprocessing.Event()
    children = [multiprocessing.Process(target=release.wait)
                for _ in range(n)]
    for child in children:
        child.start()
    time.sleep(1)                      # let them finish starting
    used = sum(proportional_kib(child.pid) for child in children)
    release.set()
    for child in children:
        child.join()
    return used / n


async def per_coroutine(n=10_000):
    release = asyncio.Event()
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    tasks = [asyncio.create_task(release.wait()) for _ in range(n)]
    await asyncio.sleep(0)
    used = tracemalloc.get_traced_memory()[0] - before
    tracemalloc.stop()
    release.set()
    await asyncio.gather(*tasks)
    return used / 1024 / n


if __name__ == "__main__":
    print(f"per process: {per_process():.0f} KiB")
    print(f"per thread: {per_thread():.0f} KiB resident")
    print(f"per task:   {asyncio.run(per_coroutine()):.1f} KiB")
