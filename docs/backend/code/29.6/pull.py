import asyncio


async def seat_updates():
    for seat in ["A1", "A2", "A3"]:
        print("producing", seat)
        yield seat


async def main():
    async for seat in seat_updates():
        print("handling ", seat)


if __name__ == "__main__":
    asyncio.run(main())
