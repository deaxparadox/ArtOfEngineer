import asyncio
import time


async def supervise(actor, max_restarts=2, window=5.0):
    """Run the actor; restart it if it crashes, but not for ever."""
    crashes = []
    while True:
        try:
            await actor.run()
        except Exception as error:
            now = time.monotonic()
            crashes = [t for t in crashes if now - t < window] + [now]
            if len(crashes) > max_restarts:
                print("supervisor: too many crashes, giving up")
                raise
            print(f"supervisor: restarting after {error}")
            actor.start()
