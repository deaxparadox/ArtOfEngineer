import threading

import psycopg

from db import connect, reset

LOCK = "SELECT 1 FROM seats WHERE seat = %s FOR UPDATE"


def grab(first, second, meet, results):
    try:
        with connect() as conn, conn.transaction():
            conn.execute(LOCK, [first])
            meet.wait()
            conn.execute(LOCK, [second])
        results.append("committed")
    except psycopg.errors.DeadlockDetected as error:
        results.append(f"rolled back: {type(error).__name__}")


if __name__ == "__main__":
    reset("A1", "A2")
    meet, results = threading.Barrier(2, timeout=5), []
    threads = [threading.Thread(
        target=grab, args=(*order, meet, results))
        for order in (("A1", "A2"), ("A2", "A1"))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(*sorted(results), sep="\n")
