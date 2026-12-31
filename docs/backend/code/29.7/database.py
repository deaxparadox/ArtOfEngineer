import os
import sqlite3
import tempfile
from multiprocessing import Process, Queue


def buy(path, buyer, results):
    db = sqlite3.connect(path, timeout=10)
    with db:                              # one transaction
        cursor = db.execute(
            "UPDATE seat SET buyer = ? "
            "WHERE name = 'A1' AND buyer IS NULL", (buyer,))
    results.put(cursor.rowcount)
    db.close()


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "theatre.db")
        db = sqlite3.connect(path)
        with db:
            db.execute("CREATE TABLE seat"
                       "(name TEXT PRIMARY KEY, buyer TEXT)")
            db.execute("INSERT INTO seat VALUES ('A1', NULL)")
        db.close()
        results = Queue()
        servers = [Process(target=buy, args=(path, f"buyer{i}", results))
                   for i in range(5)]
        for server in servers:
            server.start()
        counts = [results.get(timeout=30) for _ in servers]
        for server in servers:
            server.join()
        print("processes that sold A1:", sum(counts), "of", len(counts))


if __name__ == "__main__":
    main()
