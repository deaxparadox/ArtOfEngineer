from collections import Counter, defaultdict
from dataclasses import dataclass

WINDOW_END = 10
LIVE_CUTOFF = 15


@dataclass(frozen=True)
class Delivery:
    event_id: str
    site: str
    occurred: int
    arrived: int


DELIVERIES = (
    Delivery("e1", "A", 2, 3),
    Delivery("e2", "B", 4, 6),
    Delivery("e1", "A", 2, 8),
    Delivery("e3", "A", 7, 12),
)
VERY_LATE = Delivery("e5", "B", 9, 16)


def in_window(delivery):
    return 0 <= delivery.occurred < WINDOW_END


def batch_count(deliveries, cutoff):
    # Each retry carries the same event ID, site, and occurrence time.
    sites = {
        row.event_id: row.site
        for row in deliveries
        if in_window(row) and row.arrived < cutoff
    }
    return dict(sorted(Counter(sites.values()).items()))


def stream_updates(deliveries):
    schedule = defaultdict(list)
    for row in deliveries:
        schedule[row.arrived].append(row)

    counts = Counter()
    seen = set()
    updates = []
    reconcile = []
    for now in sorted(schedule.keys() | {WINDOW_END, LIVE_CUTOFF}):
        if now == WINDOW_END:
            updates.append((now, dict(sorted(counts.items()))))
        if now == LIVE_CUTOFF:
            seen.clear()
            counts.clear()

        for row in schedule[now]:
            if not in_window(row):
                continue
            if now >= LIVE_CUTOFF:
                reconcile.append(row.event_id)
                continue
            if row.event_id in seen:
                continue
            seen.add(row.event_id)
            counts[row.site] += 1
            if now >= WINDOW_END:
                updates.append((now, dict(sorted(counts.items()))))
    return updates, reconcile


def main():
    first_batch = batch_count(DELIVERIES, 10)
    next_batch = batch_count(DELIVERIES, 20)
    arrivals = (*DELIVERIES, VERY_LATE)
    updates, reconcile = stream_updates(arrivals)

    assert first_batch == {"A": 1, "B": 1}
    assert next_batch == {"A": 2, "B": 1}
    assert updates == [(10, first_batch), (12, next_batch)]
    assert reconcile == ["e5"]
    assert batch_count(arrivals, 20) == {"A": 2, "B": 2}

    print("Batches at 09:10 and 09:20:", first_batch, next_batch)
    print("Live updates:", updates)
    print("After live cutoff:", reconcile)
    print("Recount including e5:", batch_count(arrivals, 20))


if __name__ == "__main__":
    main()
