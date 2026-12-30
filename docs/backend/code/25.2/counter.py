import dis
import sys
import threading


class Sales:
    def __init__(self):
        self.sold = 0

    def record(self):
        self.sold += 1


def count(threads=8, each=200_000):
    sales = Sales()

    def work():
        for _ in range(each):
            sales.record()

    workers = [threading.Thread(target=work) for _ in range(threads)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    return sales.sold, threads * each


if __name__ == "__main__":
    for step in dis.get_instructions(Sales.record):
        if step.opname.startswith(("LOAD_ATTR", "BINARY", "STORE")):
            print(step.opname, step.argrepr)
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    for _ in range(5):
        got, expected = count()
        print(f"GIL {'on' if gil else 'off'}: {got} of {expected}")
