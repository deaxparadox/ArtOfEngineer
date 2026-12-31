import asyncio

seats = {"A1": None, "A2": None}


async def card_network(reply_after):
    if reply_after is None:
        await asyncio.Event().wait()      # never answers
    await asyncio.sleep(reply_after)
    return "approved"


async def book(buyer, seat, reply_after):
    if seats[seat] is not None:
        print(f"{buyer}: {seat} is taken")
        return
    seats[seat] = f"held for {buyer}"
    outcome = "unknown"
    try:
        async with asyncio.timeout(0.3):
            outcome = await card_network(reply_after)
    except TimeoutError:
        pass
    finally:                              # also on errors and cancel
        if outcome == "approved":
            seats[seat] = buyer
        elif outcome == "declined":
            seats[seat] = None
        else:
            seats[seat] = f"unknown for {buyer}"
        print(f"{buyer}: {seat} {outcome}")


async def main():
    await asyncio.gather(book("asha", "A1", 0.2),
                         book("ben", "A1", 0.1),
                         book("chen", "A2", None))
    print(seats)


if __name__ == "__main__":
    asyncio.run(main())
