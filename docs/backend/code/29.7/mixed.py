import asyncio
import hashlib
from concurrent.futures import ThreadPoolExecutor


def render(seat):
    """Stands in for drawing a ticket: computes, shares nothing."""
    return hashlib.sha256(seat.encode()).hexdigest()[:8]


async def desk(requests):                 # single owner of the seats
    seats = {}
    while True:
        buyer, seat, reply = await requests.get()
        if not reply.done():              # skip a client who left
            reply.set_result(seats.setdefault(seat, buyer) == buyer)


async def book(requests, slots, pool, buyer, seat):
    if slots.locked():                    # backpressure at the edge
        return f"{buyer}: busy, try again"
    async with slots:                     # held until the ticket exists
        loop = asyncio.get_running_loop()
        reply = loop.create_future()
        requests.put_nowait((buyer, seat, reply))
        if not await reply:
            return f"{buyer}: {seat} is taken"
        ticket = await loop.run_in_executor(pool, render, seat)
        return f"{buyer}: {seat} ticket {ticket}"


async def main():
    requests, slots = asyncio.Queue(), asyncio.Semaphore(3)
    owner = asyncio.create_task(desk(requests))
    with ThreadPoolExecutor(2) as pool:
        results = await asyncio.gather(
            book(requests, slots, pool, "asha", "A1"),
            book(requests, slots, pool, "ben", "A1"),
            book(requests, slots, pool, "chen", "A2"),
            book(requests, slots, pool, "dana", "A3"))
    owner.cancel()
    print(*results, sep="\n")


if __name__ == "__main__":
    asyncio.run(main())
