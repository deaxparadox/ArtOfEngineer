from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def create_fixture(run_db, service_db):
    with closing(sqlite3.connect(run_db)) as db, db:
        db.execute("CREATE TABLE run (id TEXT PRIMARY KEY, intent TEXT, receipt INTEGER)")
        db.execute("INSERT INTO run VALUES ('run-17', 'intent-17', NULL)")
    with closing(sqlite3.connect(service_db)) as db, db:
        db.execute("""
            CREATE TABLE draft (id INTEGER PRIMARY KEY, intent TEXT UNIQUE NOT NULL)
        """)


def send_draft(service_db, intent):
    with closing(sqlite3.connect(service_db)) as db, db:
        db.execute("INSERT INTO draft (intent) VALUES (?) ON CONFLICT DO NOTHING", (intent,))
        return db.execute("SELECT id FROM draft WHERE intent = ?", (intent,)).fetchone()[0]


def resume(run_db, service_db, *, lose_reply=False):
    with closing(sqlite3.connect(run_db)) as db, db:
        intent, receipt = db.execute(
            "SELECT intent, receipt FROM run WHERE id = 'run-17'"
        ).fetchone()
        if receipt is not None:
            return receipt

        receipt = send_draft(service_db, intent)
        if lose_reply:
            raise TimeoutError("service committed; run did not record its receipt")

        db.execute("UPDATE run SET receipt = ? WHERE id = 'run-17'", (receipt,))
        return receipt


def main():
    with TemporaryDirectory() as folder:
        run_db = Path(folder) / "run.db"
        service_db = Path(folder) / "drafts.db"
        create_fixture(run_db, service_db)
        try:
            resume(run_db, service_db, lose_reply=True)
        except TimeoutError:
            pass
        else:
            raise AssertionError("fixture should lose the first reply")

        with closing(sqlite3.connect(run_db)) as db:
            assert db.execute("SELECT receipt FROM run").fetchone() == (None,)
        with closing(sqlite3.connect(service_db)) as db:
            assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)

        assert resume(run_db, service_db) == resume(run_db, service_db) == 1
        with closing(sqlite3.connect(service_db)) as db:
            assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)
        print("one committed draft; run recovered receipt", 1)


if __name__ == "__main__":
    main()
