import asyncio

from seat_actor import SeatActor
from supervisor import Supervisor, supervise


async def main():
    hall1, hall2, cards = SeatActor([]), SeatActor([]), SeatActor([])
    halls = Supervisor(hall1, hall2, max_restarts=0)
    root = asyncio.create_task(supervise(Supervisor(halls, cards)))
    print("hall 2:", await hall2.ask(("asha", "A1")))
    try:
        await hall1.ask(("mallory", "A?"))
    except ValueError:
        print("hall 1 failed")
    print("hall 1:", await hall1.ask(("ben", "B1")))
    print("hall 2:", await hall2.ask(("ben", "A1")))
    print("cards: ", await cards.ask(("chen", "C1")))
    root.cancel()


if __name__ == "__main__":
    asyncio.run(main())
