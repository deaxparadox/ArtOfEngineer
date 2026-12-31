import asyncio


async def run(maxsize, policy="wait", requests=1000):
    queue = asyncio.Queue(maxsize)        # 0 means no limit
    peak = served = refused = 0

    async def worker():
        nonlocal served
        while True:
            await queue.get()
            for _ in range(5):            # slower than the arrivals
                await asyncio.sleep(0)
            served += 1
            queue.task_done()

    task = asyncio.create_task(worker())
    for number in range(requests):
        if policy == "refuse":
            try:
                queue.put_nowait(number)
            except asyncio.QueueFull:
                refused += 1
        else:
            await queue.put(number)       # pauses while the queue is full
        peak = max(peak, queue.qsize())
        await asyncio.sleep(0)            # the next request arrives
    await queue.join()
    task.cancel()
    return f"peak waiting {peak:4}, served {served:4}, refused {refused}"


async def main():
    print("no limit:        ", await run(0))
    print("limit 10, wait:  ", await run(10))
    print("limit 10, refuse:", await run(10, "refuse"))


if __name__ == "__main__":
    asyncio.run(main())
