import asyncio
import contextlib
import io
import unittest

import database
import mixed


class DatabaseTests(unittest.TestCase):
    def test_exactly_one_process_sells_the_seat(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            database.main()
        self.assertIn("sold A1: 1 of 5", out.getvalue())


class DeskTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_client_who_leaves_does_not_stop_the_desk(self):
        requests = asyncio.Queue()
        owner = asyncio.create_task(mixed.desk(requests))
        loop = asyncio.get_running_loop()
        gone, here = loop.create_future(), loop.create_future()
        gone.cancel()
        requests.put_nowait(("gone", "A1", gone))
        requests.put_nowait(("here", "A1", here))
        async with asyncio.timeout(1):
            self.assertTrue(await here)
        owner.cancel()

if __name__ == "__main__":
    unittest.main()
