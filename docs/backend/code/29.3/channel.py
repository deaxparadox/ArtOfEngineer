import asyncio


class Channel:
    """Unbuffered: send finishes only when a receiver has the item."""

    def __init__(self):
        self.senders = asyncio.Queue()

    async def send(self, item):
        taken = asyncio.get_running_loop().create_future()
        self.senders.put_nowait((item, taken))
        await taken

    async def receive(self):
        while True:
            item, taken = await self.senders.get()
            if not taken.done():          # sender may have given up
                taken.set_result(None)
                return item
