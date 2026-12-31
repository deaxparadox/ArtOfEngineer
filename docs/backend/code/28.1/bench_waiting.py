import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

from work import charge_card


def one_by_one(n):
    for _ in range(n):
        charge_card()


def threads(n):
    with ThreadPoolExecutor(n) as pool:
        for _ in range(n):
            pool.submit(charge_card)


async def charge_card_async():
    await asyncio.sleep(0.1)


async def gather(n):
    await asyncio.gather(*(charge_card_async() for _ in range(n)))


def coroutines(n):
    asyncio.run(gather(n))


if __name__ == "__main__":
    for way in (one_by_one, threads, coroutines):
        start = time.perf_counter()
        way(20)
        print(f"{way.__name__:11} {time.perf_counter() - start:.2f}s")
