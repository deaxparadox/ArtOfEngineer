import threading

from db import connect, owners, reset


def book(name, meet, answers):
    with connect() as conn, conn.transaction():
        row = conn.execute(
            "SELECT owner FROM seats WHERE seat = 'A7'").fetchone()
        meet.wait()                  # both have read "free"
        if row[0] is None:
            conn.execute(
                "UPDATE seats SET owner = %s WHERE seat = 'A7'",
                [name])
            answers[name] = True
        else:
            answers[name] = False


if __name__ == "__main__":
    reset("A7")
    meet, answers = threading.Barrier(2, timeout=5), {}
    threads = [threading.Thread(target=book, args=(n, meet, answers))
               for n in ("Asha", "Ben")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("told yes:", sorted(n for n, ok in answers.items() if ok))
    print("rows owned:", sum(o is not None for o in owners().values()))
