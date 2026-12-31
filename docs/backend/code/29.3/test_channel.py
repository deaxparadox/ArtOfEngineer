import asyncio
import unittest

from channel import Channel


class ChannelTests(unittest.IsolatedAsyncioTestCase):
    async def test_send_waits_for_receive(self):
        channel = Channel()
        sending = asyncio.create_task(channel.send(1))
        await asyncio.sleep(0.01)
        self.assertFalse(sending.done())
        self.assertEqual(await channel.receive(), 1)
        await sending

    async def test_abandoned_send_is_not_delivered(self):
        channel = Channel()
        with self.assertRaises(TimeoutError):
            async with asyncio.timeout(0.01):
                await channel.send("gave up")
        waiting = asyncio.create_task(channel.send("fresh"))
        self.assertEqual(await channel.receive(), "fresh")
        await waiting


if __name__ == "__main__":
    unittest.main()
