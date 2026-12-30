import threading

from db import connect, owners, reset

CLAIM = """
    UPDATE seats SET owner = %s
    WHERE seat = 'A7' AND owner IS NULL
"""


def demo():
    reset("A7")
    with connect() as asha, connect() as ben:
        results = {}
        ben_started = threading.Thread(
            target=lambda: results.update(
                Ben=ben.execute(CLAIM, ["Ben"]).rowcount))
        with asha.transaction():
            results["Asha"] = asha.execute(CLAIM, ["Asha"]).rowcount
            ben_started.start()
            ben_started.join(0.5)    # Asha has not committed yet
            print("Ben waiting:", ben_started.is_alive())
        ben_started.join()
    print("rows changed:", dict(sorted(results.items())))
    print(owners())


if __name__ == "__main__":
    demo()
