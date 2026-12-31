import asyncio

left = 1


async def sell_with_await(name, sold):
    global left
    if left > 0:
        await asyncio.sleep(0)       # other coroutines may run here
        left -= 1
        sold.append(name)


async def sell_without_await(name, sold):
    global left
    if left > 0:
        left -= 1
        sold.append(name)


async def race(sell):
    global left
    left, sold = 1, []
    await asyncio.gather(sell("asha", sold), sell("ben", sold))
    return sold


if __name__ == "__main__":
    print(asyncio.run(race(sell_with_await)))
    print(asyncio.run(race(sell_without_await)))
