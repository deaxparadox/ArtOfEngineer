import asyncio


class Actor:
    def __init__(self):
        self.mailbox = asyncio.Queue()    # the only way in

    def tell(self, message):
        self.mailbox.put_nowait((message, None))

    async def ask(self, message):
        reply = asyncio.get_running_loop().create_future()
        self.mailbox.put_nowait((message, reply))
        return await reply

    async def run(self):
        while True:
            message, reply = await self.mailbox.get()
            try:
                result = self.handle(message)
            except Exception as error:
                if reply and not reply.done():
                    reply.set_exception(error)    # do not leave it hanging
                raise                             # let it crash
            if reply and not reply.done():
                reply.set_result(result)
