import asyncio
from time import sleep


async def probe(offload):
    loop = asyncio.get_running_loop()
    ready = loop.create_future()
    due = loop.time() + .010
    handle = loop.call_at(due, lambda: ready.set_result(loop.time() - due))
    try:
        if offload:
            await asyncio.to_thread(sleep, .060)
        else:
            sleep(.060)
        lag = await ready
        return 1000 * lag
    finally:
        handle.cancel()


async def main():
    for offload in (False, True):
        lag_ms = await probe(offload)
        assert lag_ms >= 0
        print(f"offload={offload}: deadline callback lag {lag_ms:.2f} ms")


if __name__ == "__main__":
    asyncio.run(main())
