import asyncio
import unittest

from seat_actor import SeatActor
from supervisor import Supervisor, supervise


class ActorTests(unittest.IsolatedAsyncioTestCase):
    async def test_state_survives_a_restart(self):
        desk = SeatActor(journal=[])
        boss = asyncio.create_task(supervise(desk))
        self.assertEqual(await desk.ask(("asha", "A1")), "yours")
        with self.assertRaises(ValueError):
            await desk.ask(("x", "A?"))
        self.assertEqual(await desk.ask(("ben", "A1")), "taken")
        boss.cancel()


    async def test_a_branch_gives_up_and_its_parent_restarts_it(self):
        desk = SeatActor(journal=[])
        branch = Supervisor(desk, max_restarts=0)
        root = asyncio.create_task(supervise(Supervisor(branch)))
        with self.assertRaises(ValueError):
            await desk.ask(("x", "A?"))
        async with asyncio.timeout(1):
            self.assertEqual(await desk.ask(("ben", "A1")), "yours")
        root.cancel()

if __name__ == "__main__":
    unittest.main()
