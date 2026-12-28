"""Count nested attempts and rehearse a bounded retry schedule locally."""

from collections import Counter
from math import prod
from random import Random


def admit_retries(delays_ms, *, tokens, deadline_ms, attempt_ms):
    admitted = []
    for delay_ms in sorted(delays_ms):
        if delay_ms + attempt_ms > deadline_ms:
            break
        if tokens == 0:
            break
        admitted.append(delay_ms)
        tokens -= 1
    return admitted


def peak_starts(delays_ms, width_ms=25):
    buckets = Counter(delay_ms // width_ms for delay_ms in delays_ms)
    return max(buckets.values(), default=0)


def main():
    originals = 10
    nested = originals * prod((2, 3, 2))
    fixed = [100] * originals
    rng = Random(42)
    jittered = [rng.randrange(100) for _ in range(originals)]
    admitted = admit_retries(jittered, tokens=4, deadline_ms=105, attempt_ms=25)

    assert nested == 120
    assert len(fixed) == len(jittered) == 10
    assert peak_starts(fixed) == 10
    assert peak_starts(jittered) == 4
    assert admitted == [3, 13, 14, 17]
    assert admit_retries([80, 81], tokens=4, deadline_ms=105, attempt_ms=25) == [80]
    assert admit_retries([0], tokens=0, deadline_ms=105, attempt_ms=25) == []
    print(f"Nested ceiling: {nested} starts for {originals} originals")
    print(f"Peak starts per 25 ms: fixed={peak_starts(fixed)}, "
          f"jitter={peak_starts(jittered)}")
    print(f"Budgeted schedule: {admitted} ms, {originals + len(admitted)} starts total")


if __name__ == "__main__":
    main()
