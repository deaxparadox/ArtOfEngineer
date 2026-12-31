def travelled(start, order):
    """Floors moved when the stops are visited in this order."""
    total = 0
    for floor in order:
        total += abs(floor - start)
        start = floor
    return total


def nearest_first(start, waiting, new_after_stop, stops):
    """Serve the closest floor; a new request arrives after each stop."""
    served = []
    for _ in range(stops):
        start = min(waiting, key=lambda f: (abs(f - start), f))
        waiting.remove(start)
        served.append(start)
        waiting.add(new_after_stop(start))
    return served


if __name__ == "__main__":
    print(travelled(0, [5, 1, 4, 2]))
    print(travelled(0, [1, 2, 4, 5]))
    busy = lambda floor: 0 if floor == 1 else 1
    print(nearest_first(0, {1, 5}, busy, 8))
