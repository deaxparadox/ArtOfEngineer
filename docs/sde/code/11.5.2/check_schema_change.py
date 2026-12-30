import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def migrate(db, *, fail=False):
    with db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 2:
            return
        if version != 1:
            raise ValueError(f"unsupported schema version {version}")
        db.execute("ALTER TABLE jobs ADD COLUMN parser_version TEXT")
        db.execute("UPDATE jobs SET parser_version = 'legacy' WHERE parser_version IS NULL")
        if fail:
            raise RuntimeError("simulated stop before commit")
        db.execute("PRAGMA user_version = 2")


def main():
    with TemporaryDirectory() as folder:
        with closing(sqlite3.connect(Path(folder) / "jobs.sqlite")) as db:
            with db:
                db.execute("CREATE TABLE jobs (request_key TEXT PRIMARY KEY, document TEXT)")
                db.execute("PRAGMA user_version = 1")
                db.execute("INSERT INTO jobs VALUES ('arrival-17', 'F-1042')")
            try:
                migrate(db, fail=True)
            except RuntimeError:
                pass
            else:
                raise AssertionError("expected injected migration failure")
            assert db.execute("PRAGMA user_version").fetchone() == (1,)
            assert [column[1] for column in db.execute("PRAGMA table_info(jobs)")] == [
                "request_key", "document",
            ]
            migrate(db)
            migrate(db)
            with db:
                db.execute("INSERT INTO jobs (request_key, document) VALUES ('arrival-18', 'F-1043')")
            rows = db.execute("SELECT * FROM jobs ORDER BY request_key").fetchall()
            assert rows == [("arrival-17", "F-1042", "legacy"), ("arrival-18", "F-1043", None)]
    print("Rollback preserved schema 1. Schema 2 preserved old rows and accepted an old writer.")


if __name__ == "__main__":
    main()
