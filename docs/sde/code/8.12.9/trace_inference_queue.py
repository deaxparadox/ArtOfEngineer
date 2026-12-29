from collections import deque
from math import ceil
from statistics import median


def simulate(arrivals, workers, service_ms, deadline_ms):
    finishes = deque()
    waits, durations = [], []
    refused = 0

    for arrival in arrivals:
        while finishes and finishes[0] <= arrival:
            finishes.popleft()
        start = arrival if len(finishes) < workers else finishes[-workers]
        finish = start + service_ms
        if finish > arrival + deadline_ms:
            refused += 1
            continue
        waits.append(start - arrival)
        durations.append(finish - arrival)
        finishes.append(finish)

    return waits, durations, refused


def main():
    arrivals = [i * 25 for i in range(20)]
    for workers in (1, 2):
        waits, durations, refused = simulate(arrivals, workers, service_ms=40, deadline_ms=100)
        p95 = sorted(durations)[ceil(0.95 * len(durations)) - 1]
        print(f"slots={workers}: admitted={len(durations)}, refused={refused}, "
              f"median queue={median(waits):g} ms, p95 completion={p95} ms")
        if workers == 1:
            assert waits[:5] == [0, 15, 30, 45, 60]
            assert refused == 6
        else:
            assert set(waits) == {0} and refused == 0


if __name__ == "__main__":
    main()
