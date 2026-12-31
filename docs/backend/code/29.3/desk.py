import asyncio

from channel import Channel


async def ticket_desk(requests):
    seats = {"A1": None, "A2": None}      # nobody else can see this
    while (request := await requests.receive()) is not None:
        buyer, seat, reply = request
        if seats[seat] is None:
            seats[seat] = buyer
            await reply.send("yours")
        else:
            await reply.send("taken")


async def buy(requests, buyer, seat):
    reply = Channel()
    await requests.send((buyer, seat, reply))
    print(f"{buyer} {seat}: {await reply.receive()}")


async def main():
    requests = Channel()
    desk = asyncio.create_task(ticket_desk(requests))
    await asyncio.gather(buy(requests, "asha", "A1"),
                         buy(requests, "ben", "A1"),
                         buy(requests, "chen", "A2"))
    await requests.send(None)             # no more requests
    await desk


if __name__ == "__main__":
    asyncio.run(main())
