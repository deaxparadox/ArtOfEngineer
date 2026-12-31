import asyncio

from channel import Channel


async def first_of(channels):
    """Receive from whichever named channel is ready first."""
    waits = {asyncio.create_task(channel.receive()): name
             for name, channel in channels.items()}
    try:
        await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in waits:                # leave no receiver behind
            task.cancel()
    return [(name, task.result()) for task, name in waits.items()
            if task.done() and not task.cancelled()]


async def main():
    bookings, cancellations = Channel(), Channel()
    sender = asyncio.create_task(cancellations.send("cancel A1"))
    print(await first_of({"book": bookings,
                          "cancel": cancellations}))
    await sender


if __name__ == "__main__":
    asyncio.run(main())
