import asyncio

from seat_actor import SeatActor
from supervisor import supervise


async def main():
    desk = SeatActor(journal=[])
    boss = asyncio.create_task(supervise(desk))
    print("asha:", await desk.ask(("asha", "A1")))
    try:
        await desk.ask(("mallory", "A?"))
    except ValueError as error:
        print("mallory:", error)
    print("ben:", await desk.ask(("ben", "A1")))
    for _ in range(2):
        desk.tell(("mallory", "A?"))
    try:
        await boss
    except ValueError:
        print("the failure reached our caller")


if __name__ == "__main__":
    asyncio.run(main())
