import asyncio

from channel import Channel


async def clerk(name, outbox, inbox):
    await outbox.send(f"seat list from {name}")   # both send first
    return await inbox.receive()


async def main():
    to_box, to_web = Channel(), Channel()
    try:
        async with asyncio.timeout(0.2):
            await asyncio.gather(clerk("web", to_box, to_web),
                                 clerk("box office", to_web, to_box))
    except TimeoutError:
        print("deadlock: each is waiting for the other to receive")


if __name__ == "__main__":
    asyncio.run(main())
