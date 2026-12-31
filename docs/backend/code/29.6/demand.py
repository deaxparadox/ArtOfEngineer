import asyncio


class Subscription:
    """The publisher sends no more than the subscriber asked for."""

    def __init__(self):
        self.wanted = 0
        self.changed = asyncio.Event()

    def request(self, n):
        if n <= 0:
            raise ValueError("request a positive number")
        self.wanted += n
        self.changed.set()

    async def permit(self):
        while self.wanted == 0:
            self.changed.clear()
            await self.changed.wait()
        self.wanted -= 1


async def publisher(items, subscription, inbox):
    for item in items:
        await subscription.permit()
        print("  sent", item)
        inbox.put_nowait(item)


async def main():
    subscription, inbox = Subscription(), asyncio.Queue()
    task = asyncio.create_task(
        publisher(["A1", "A2", "A3", "A4", "A5"], subscription, inbox))
    for batch in (2, 3):
        print(f"request({batch})")
        subscription.request(batch)
        for _ in range(batch):
            print("  handled", await inbox.get())
    await task


if __name__ == "__main__":
    asyncio.run(main())
