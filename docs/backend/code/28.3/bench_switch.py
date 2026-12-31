import asyncio
import multiprocessing
import queue
import threading
import time

N = 20_000


def generators():
    def forever():
        while True:
            yield
    a, b = forever(), forever()
    start = time.perf_counter()
    for _ in range(N):
        next(a)
        next(b)
    return (time.perf_counter() - start) / (2 * N)


async def tasks_switch():
    async def spin():
        for _ in range(N):
            await asyncio.sleep(0)
    start = time.perf_counter()
    await asyncio.gather(spin(), spin())
    return (time.perf_counter() - start) / (2 * N)


def echo(inbox, outbox):
    for _ in range(N):
        outbox.put(inbox.get())


def ping_pong(make_queue, worker_type):
    there, back = make_queue(), make_queue()
    worker = worker_type(target=echo, args=(there, back))
    worker.start()
    there.put(0), back.get()             # wait until it is running
    start = time.perf_counter()
    for i in range(N - 1):
        there.put(i)
        back.get()
    elapsed = time.perf_counter() - start
    worker.join()
    return elapsed / (2 * (N - 1))


if __name__ == "__main__":
    for label, seconds in [
        ("generator resume", generators()),
        ("asyncio task", asyncio.run(tasks_switch())),
        ("thread handoff", ping_pong(queue.Queue, threading.Thread)),
        ("thread, mp.Queue", ping_pong(multiprocessing.Queue,
                                       threading.Thread)),
        ("process handoff", ping_pong(multiprocessing.Queue,
                                      multiprocessing.Process)),
    ]:
        print(f"{label:17} {seconds * 1e6:6.2f} microseconds")
