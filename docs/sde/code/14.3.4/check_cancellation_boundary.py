import asyncio
from contextlib import closing
import sqlite3


async def handle(db, entered, hold, released, *, commit_first):
    try:
        if commit_first:
            with db:
                db.execute("INSERT INTO jobs VALUES ('F-1042')")
        entered.set()
        await hold.wait()
        if not commit_first:
            with db:
                db.execute("INSERT INTO jobs VALUES ('F-1042')")
    finally:
        released.set()


async def exercise(commit_first):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE jobs (invoice TEXT PRIMARY KEY)")
        entered, hold, released = asyncio.Event(), asyncio.Event(), asyncio.Event()
        task = asyncio.create_task(handle(db, entered, hold, released, commit_first=commit_first))
        try:
            await asyncio.wait_for(entered.wait(), timeout=2)
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        assert task.cancelled() and released.is_set()
        rows = db.execute("SELECT invoice FROM jobs").fetchall()
        assert rows == ([("F-1042",)] if commit_first else [])
        return len(rows)


async def main():
    before, after = await exercise(False), await exercise(True)
    print(f"Cancellation before commit left {before} rows; after commit left {after}.")


if __name__ == "__main__":
    asyncio.run(main())
