import asyncio
import unittest

from seat_actor import SeatActor
from supervisor import supervise


class ActorTests(unittest.IsolatedAsyncioTestCase):
    async def test_state_survives_a_restart(self):
        desk = SeatActor(journal=[])
        boss = asyncio.create_task(supervise(desk))
        self.assertEqual(await desk.ask(("asha", "A1")), "yours")
        with self.assertRaises(ValueError):
            await desk.ask(("x", "A?"))
        self.assertEqual(await desk.ask(("ben", "A1")), "taken")
        boss.cancel()


if __name__ == "__main__":
    unittest.main()
