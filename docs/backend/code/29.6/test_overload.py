import unittest

from overload import run


class OverloadTests(unittest.IsolatedAsyncioTestCase):
    async def test_waiting_loses_nothing(self):
        self.assertIn("served  200, refused 0",
                      await run(10, requests=200))


if __name__ == "__main__":
    unittest.main()
