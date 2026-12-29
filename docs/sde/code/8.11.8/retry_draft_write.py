from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier


def create_draft(path, tenant, intent, visit, site, revision):
    request = json.dumps([visit, site, revision], separators=(",", ":"))
    with closing(sqlite3.connect(path, autocommit=True, timeout=5)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            existing = db.execute(
                "SELECT id, request FROM draft WHERE tenant = ? AND intent = ?",
                (tenant, intent),
            ).fetchone()
            if existing is None:
                receipt = db.execute(
                    "INSERT INTO draft (tenant, intent, request) VALUES (?, ?, ?)",
                    (tenant, intent, request),
                ).lastrowid
            else:
                receipt, original = existing
                if original != request:
                    raise ValueError("intent already used for a different draft")
            db.execute("COMMIT")
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
    return receipt


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "drafts.db"
        with closing(sqlite3.connect(path)) as db:
            db.execute("""
                CREATE TABLE draft (
                    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL,
                    intent TEXT NOT NULL, request TEXT NOT NULL,
                    UNIQUE (tenant, intent)
                )
            """)

        start = Barrier(2)

        def submit(*, lose_reply):
            start.wait(timeout=5)
            receipt = create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W10")
            if lose_reply:
                raise TimeoutError("reply lost after commit")
            return receipt

        with ThreadPoolExecutor(max_workers=2) as workers:
            lost = workers.submit(submit, lose_reply=True)
            confirmed = workers.submit(submit, lose_reply=False)
            try:
                lost.result()
            except TimeoutError:
                pass
            else:
                raise AssertionError("the first client should observe a timeout")
            receipt = confirmed.result()

        retry = create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W10")
        assert retry == receipt
        try:
            create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W11")
        except ValueError as error:
            assert "different draft" in str(error)
        else:
            raise AssertionError("different operation reused the same intent")

        with closing(sqlite3.connect(path)) as db:
            count = db.execute("SELECT COUNT(*) FROM draft").fetchone()[0]
        assert count == 1
        print(f"concurrent submissions and a later retry resolved to draft {receipt}; rows={count}")


if __name__ == "__main__":
    main()
