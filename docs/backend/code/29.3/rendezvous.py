import asyncio

from channel import Channel


async def main():
    channel = Channel()

    async def sender():
        print("sender: sending")
        await channel.send("ticket 1")
        print("sender: it was taken")

    task = asyncio.create_task(sender())
    await asyncio.sleep(0.05)
    print("receiver: ready now")
    print("receiver: got", await channel.receive())
    await task


if __name__ == "__main__":
    asyncio.run(main())
