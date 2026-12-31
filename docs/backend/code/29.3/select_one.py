import asyncio

from channel import Channel


async def first_of(*channels):
    """Receive from whichever channel has an item first."""
    waits = [asyncio.create_task(c.receive()) for c in channels]
    done, pending = await asyncio.wait(
        waits, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    return [task.result() for task in done]


async def main():
    bookings, cancellations = Channel(), Channel()
    sender = asyncio.create_task(cancellations.send("cancel A1"))
    print(await first_of(bookings, cancellations))
    await sender


if __name__ == "__main__":
    asyncio.run(main())
