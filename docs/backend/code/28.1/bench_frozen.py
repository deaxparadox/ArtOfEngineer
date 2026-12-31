import asyncio
import time


async def heartbeat(beats):
    while True:
        await asyncio.sleep(0.05)
        beats.append(1)


async def main(block):
    beats = []
    task = asyncio.create_task(heartbeat(beats))
    await asyncio.sleep(0)
    if block:
        time.sleep(0.5)                   # a blocking call
    else:
        await asyncio.to_thread(time.sleep, 0.5)
    task.cancel()
    return len(beats)


if __name__ == "__main__":
    print("time.sleep:", asyncio.run(main(block=True)), "beats")
    print("to_thread: ", asyncio.run(main(block=False)), "beats")
