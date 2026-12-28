"""Follow queue age and depth in a synthetic FIFO worker exercise."""

from collections import deque


def snapshot(pending, now):
    oldest_age = now - pending[0] if pending else None
    return len(pending), oldest_age


def advance_minute(pending, now, *, arrivals, completed_capacity):
    pending.extend([now] * arrivals)
    completions = min(completed_capacity, len(pending))
    for _ in range(completions):
        pending.popleft()
    return snapshot(pending, now + 1)


def main():
    pending = deque([2] * 120)
    assert snapshot(pending, 5) == (120, 3)
    stalled = advance_minute(pending, 5, arrivals=0, completed_capacity=0)
    assert stalled == (120, 4)

    for minute in range(6, 9):
        strained = advance_minute(pending, minute, arrivals=60, completed_capacity=50)
    assert strained == (150, 3)

    recovery = []
    for minute in range(9, 14):
        depth, age = advance_minute(pending, minute, arrivals=50, completed_capacity=80)
        recovery.append(depth)
    assert recovery == [120, 90, 60, 30, 0]
    assert age is None
    print(f"Stalled (depth, oldest age in minutes): {stalled}")
    print(f"Under load (depth, oldest age in minutes): {strained}")
    print(f"Drain depth per minute: {recovery}")


if __name__ == "__main__":
    main()
