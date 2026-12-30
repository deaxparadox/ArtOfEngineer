import random
import threading
import time

from house import House, run

ROUNDS = 5


def polite_swap(house, mine, theirs, meet, backoff):
    for attempt in range(1, ROUNDS + 1):
        with house.locks[mine]:
            meet(attempt)
            got = house.locks[theirs].acquire(blocking=False)
            if got:
                house.locks[theirs].release()
                return f"got both on attempt {attempt}"
            meet(attempt)   # both have failed before either lets go
        backoff()
    return f"gave up after {ROUNDS} attempts"


def demo(label, backoff_for, meet_for):
    house = House({"A1": "Asha", "A2": "Ben"})
    meet = meet_for()
    results = run(
        ("Asha", lambda: polite_swap(
            house, "A1", "A2", meet, backoff_for("Asha"))),
        ("Ben", lambda: polite_swap(
            house, "A2", "A1", meet, backoff_for("Ben"))))
    for name, result in results.items():
        print(f"{label} {name} {result}")


def lockstep():
    barrier = threading.Barrier(2)
    return lambda attempt: barrier.wait()


def first_time_only():
    barrier = threading.Barrier(2)

    def meet(attempt):          # force the bad start, then let go
        if attempt == 1:
            barrier.wait()

    return meet


if __name__ == "__main__":
    demo("same wait:  ", lambda name: lambda: None, lockstep)

    seeds = {"Asha": random.Random(1), "Ben": random.Random(2)}
    demo("random wait:",
         lambda name: lambda: time.sleep(
             seeds[name].uniform(0, 0.2)),
         first_time_only)
