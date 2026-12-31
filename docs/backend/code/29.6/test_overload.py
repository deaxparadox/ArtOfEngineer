import unittest

from demand import Subscription
from overload import run


class OverloadTests(unittest.IsolatedAsyncioTestCase):
    async def test_waiting_loses_nothing(self):
        self.assertIn("served  200, refused 0",
                      await run(10, requests=200))


    async def test_demand_must_be_positive(self):
        with self.assertRaises(ValueError):
            Subscription().request(-1)

if __name__ == "__main__":
    unittest.main()
