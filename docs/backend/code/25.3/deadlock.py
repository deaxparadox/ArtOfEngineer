import threading

from house import House, run


def swap(house, mine, theirs):
    with house.locks[mine]:
        house.pause()
        # "timeout" only so that the demonstration can end
        if not house.locks[theirs].acquire(timeout=1):
            house.pause()      # let nothing go until both failed
            return f"holds {mine}, waited 1 s for {theirs}"
        try:
            a, b = house.owner[mine], house.owner[theirs]
            house.owner[mine], house.owner[theirs] = b, a
            return "swapped"
        finally:
            house.locks[theirs].release()


if __name__ == "__main__":
    meet = threading.Barrier(2)
    house = House({"A1": "Asha", "A2": "Ben"}, pause=meet.wait)
    for name, result in run(
            ("Asha", lambda: swap(house, "A1", "A2")),
            ("Ben", lambda: swap(house, "A2", "A1"))).items():
        print(f"{name}: {result}")
