import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = """
    CREATE TABLE cursor_state (stream INTEGER PRIMARY KEY, next_offset INTEGER NOT NULL);
    INSERT INTO cursor_state VALUES (0, 0);
    CREATE TABLE seen (event_id TEXT PRIMARY KEY NOT NULL, site TEXT NOT NULL);
    CREATE TABLE totals (site TEXT PRIMARY KEY NOT NULL, count INTEGER NOT NULL);
"""


def consume(path, offset, event_id, site, *, fail_before_commit=False):
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            (expected,) = db.execute(
                "SELECT next_offset FROM cursor_state WHERE stream = 0"
            ).fetchone()
            if offset > expected:
                raise ValueError(f"Expected offset {expected}, got {offset}")
            if offset == expected:
                inserted = db.execute(
                    "INSERT INTO seen VALUES (?, ?) ON CONFLICT(event_id) DO NOTHING",
                    (event_id, site),
                ).rowcount
                if inserted:
                    db.execute("""
                        INSERT INTO totals VALUES (?, 1)
                        ON CONFLICT(site) DO UPDATE SET count = count + 1
                    """, (site,))
                else:
                    actual = db.execute("SELECT site FROM seen WHERE event_id = ?", (event_id,))
                    if actual.fetchone() != (site,):
                        raise ValueError("Event ID repeated with conflicting site")
                db.execute("UPDATE cursor_state SET next_offset = ? WHERE stream = 0", (offset + 1,))
                if fail_before_commit:
                    raise TimeoutError("Worker interrupted before commit")
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise


def state(path):
    with closing(sqlite3.connect(path, autocommit=False)) as db:
        (next_offset,) = db.execute("SELECT next_offset FROM cursor_state").fetchone()
        return next_offset, dict(db.execute("SELECT site, count FROM totals ORDER BY site"))


def main():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.executescript(SCHEMA)
        try:
            consume(path, 0, "e1", "A", fail_before_commit=True)
        except TimeoutError:
            assert state(path) == (0, {})
        else:
            raise AssertionError("Expected the pre-commit interruption")

        # Commit on one connection. Simulate the acknowledgement being lost.
        consume(path, 0, "e1", "A")
        assert state(path) == (1, {"A": 1})
        consume(path, 0, "e1", "A")
        assert state(path) == (1, {"A": 1})

        try:
            consume(path, 2, "e3", "A")
        except ValueError:
            assert state(path) == (1, {"A": 1})
        else:
            raise AssertionError("Expected the consumer to detect the missing position")

        consume(path, 1, "e2", "B")
        consume(path, 2, "e3", "A")
        consume(path, 3, "e1", "A")
        assert state(path) == (4, {"A": 2, "B": 1})
        print("Same-offset and new-offset retries counted e1 once.")
        print("Committed next offset and report:", state(path))


if __name__ == "__main__":
    main()
