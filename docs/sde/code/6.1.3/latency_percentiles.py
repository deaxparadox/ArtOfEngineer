"""Summarize Guide's synthetic request outcomes by exposure."""

from dataclasses import dataclass

TARGET_MS = 8_000
PERCENTILES = (50, 95, 99)


@dataclass(frozen=True)
class LatencyReport:
    attempts: int
    timeouts: int
    on_time: int
    mean_ms: float | None
    percentiles_ms: tuple[int | None, ...]


def nearest_rank(ordered_ms: list[int], percentile: int) -> int | None:
    """Return the nearest-rank percentile of pre-sorted observations."""
    if not 1 <= percentile <= 100:
        raise ValueError("percentile must be between 1 and 100")
    if not ordered_ms:
        return None
    rank = (percentile * len(ordered_ms) + 99) // 100
    return ordered_ms[rank - 1]


def summarize(attempts_ms: list[int | None]) -> LatencyReport:
    """Count each attempt once. None represents a timed-out attempt."""
    successful_ms = sorted(elapsed for elapsed in attempts_ms if elapsed is not None)
    on_time = sum(elapsed <= TARGET_MS for elapsed in successful_ms)
    return LatencyReport(
        attempts=len(attempts_ms),
        timeouts=len(attempts_ms) - len(successful_ms),
        on_time=on_time,
        mean_ms=sum(successful_ms) / len(successful_ms) if successful_ms else None,
        percentiles_ms=tuple(nearest_rank(successful_ms, p) for p in PERCENTILES),
    )


def main() -> None:
    original = [2_000] * 900
    enabled = [2_000] * 80 + [6_000] * 12 + [9_000] * 6 + [None] * 2
    original_report = summarize(original)
    enabled_report = summarize(enabled)
    pooled = summarize(original + enabled)

    assert original_report == LatencyReport(900, 0, 900, 2_000, (2_000, 2_000, 2_000))
    assert enabled_report == LatencyReport(100, 2, 92, 286_000 / 98, (2_000, 9_000, 9_000))
    assert pooled == LatencyReport(1_000, 2, 992, 2_086_000 / 998, (2_000, 2_000, 6_000))

    steady = summarize([2_000] * 100)
    uneven = summarize([1_000] * 90 + [11_000] * 10)
    assert steady.mean_ms == uneven.mean_ms == 2_000
    assert steady.percentiles_ms == (2_000, 2_000, 2_000)
    assert uneven.percentiles_ms == (1_000, 11_000, 11_000)

    assert summarize([8_000, 8_001]).on_time == 1
    assert summarize([None]) == LatencyReport(1, 1, 0, None, (None, None, None))
    assert summarize([]) == LatencyReport(0, 0, 0, None, (None, None, None))
    assert nearest_rank([2_000, 6_000], 99) == 6_000

    for label, report in (
        ("Original", original_report), ("Enabled", enabled_report), ("Pooled", pooled)
    ):
        print(
            f"{label}: p50/p95/p99={report.percentiles_ms} ms, "
            f"on time={report.on_time}/{report.attempts}, timeouts={report.timeouts}"
        )


if __name__ == "__main__":
    main()
