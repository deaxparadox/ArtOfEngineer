import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

DAY = "2026-12-28"

SCHEMA = """
    CREATE TABLE report (
        day TEXT NOT NULL,
        revision INTEGER NOT NULL,
        manifest TEXT NOT NULL,
        transform TEXT NOT NULL,
        counts TEXT NOT NULL,
        PRIMARY KEY (day, revision)
    );
    CREATE TABLE current_report (
        day TEXT PRIMARY KEY NOT NULL,
        revision INTEGER NOT NULL,
        FOREIGN KEY (day, revision) REFERENCES report(day, revision)
    );
"""


def publish(path, day, revision, manifest, transform, counts):
    key = (day, revision)
    payload = (manifest, transform, json.dumps(counts, sort_keys=True))

    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.execute("""
                INSERT INTO report VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(day, revision) DO NOTHING
            """, (*key, *payload))
            stored = db.execute("""
                SELECT manifest, transform, counts
                FROM report WHERE day = ? AND revision = ?
            """, key).fetchone()
            if stored != payload:
                raise ValueError("Publication key reused with different contents")
            db.execute("""
                INSERT INTO current_report VALUES (?, ?)
                ON CONFLICT(day) DO UPDATE SET revision = excluded.revision
                WHERE excluded.revision > current_report.revision
            """, key)
    return key


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "reports.sqlite"
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.executescript(SCHEMA)

        def publish_first():
            return publish(path, DAY, 1, "dispatch-r1", "counts-v1", {"A": 1, "B": 2})

        def lose_acknowledgement():
            publish_first()
            raise TimeoutError("Worker lost the result after commit")

        try:
            lose_acknowledgement()
        except TimeoutError:
            with ThreadPoolExecutor(max_workers=2) as pool:
                retry_one = pool.submit(publish_first)
                retry_two = pool.submit(publish_first)
                assert retry_one.result() == retry_two.result() == (DAY, 1)

        corrected = publish(path, DAY, 2, "dispatch-r2", "counts-v1", {"A": 2, "B": 2})
        stale_receipt = publish_first()
        assert corrected == (DAY, 2) and stale_receipt == (DAY, 1)

        try:
            publish(path, DAY, 1, "dispatch-r2", "counts-v2", {"A": 2, "B": 2})
        except ValueError:
            print("Changed payload under revision 1 rejected.")
        else:
            raise AssertionError("Expected the publication identity conflict")

        with closing(sqlite3.connect(path)) as db:
            history = db.execute("SELECT revision, counts FROM report ORDER BY revision").fetchall()
            current = db.execute("SELECT revision FROM current_report WHERE day = ?", (DAY,)).fetchone()
        assert [(revision, json.loads(counts)) for revision, counts in history] == [
            (1, {"A": 1, "B": 2}),
            (2, {"A": 2, "B": 2}),
        ]
        assert current == (2,)
        print("Both retries recovered revision 1. Current revision:", current[0])


if __name__ == "__main__":
    main()
