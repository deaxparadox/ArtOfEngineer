"""Compare task cost, reviewed outcomes, and latency in two synthetic cohorts."""

from dataclasses import dataclass
from decimal import Decimal


DEADLINE_MS = 8000


@dataclass(frozen=True)
class Outcome:
    status: str
    elapsed_ms: int


@dataclass(frozen=True)
class Report:
    attempts: int
    successful: int
    timely_successful: int
    cost_per_attempt: Decimal
    cost_per_success: Decimal | None
    all_p95_ms: int
    successful_p95_ms: int | None


def p95_ms(samples):
    if not samples:
        return None
    rank = (95 * len(samples) + 99) // 100
    return sorted(samples)[rank - 1]


def summarize(eligible_ids, outcomes, spend_cents):
    if not eligible_ids or outcomes.keys() != eligible_ids:
        raise ValueError("expected one terminal outcome for every eligible attempt")
    if any(row.status not in {"useful", "unhelpful", "failed"} or row.elapsed_ms < 0
           for row in outcomes.values()):
        raise ValueError("expected reviewed outcomes with terminal duration")

    all_times = [row.elapsed_ms for row in outcomes.values()]
    useful_times = [row.elapsed_ms for row in outcomes.values() if row.status == "useful"]
    attempts = len(eligible_ids)
    successful = len(useful_times)
    spend = Decimal(spend_cents) / 100
    return Report(
        attempts=attempts,
        successful=successful,
        timely_successful=sum(ms <= DEADLINE_MS for ms in useful_times),
        cost_per_attempt=spend / attempts,
        cost_per_success=spend / successful if successful else None,
        all_p95_ms=p95_ms(all_times),
        successful_p95_ms=p95_ms(useful_times),
    )


def fixture(groups):
    records = [Outcome(status, elapsed_ms)
               for count, status, elapsed_ms in groups
               for _ in range(count)]
    return dict(enumerate(records, start=1))


def main():
    eligible = set(range(1, 1001))
    baseline = fixture(((870, "useful", 5000), (30, "useful", 9000),
                        (50, "unhelpful", 4000), (50, "failed", 10000)))
    candidate = fixture(((750, "useful", 4000), (50, "useful", 11000),
                         (70, "unhelpful", 3000), (130, "failed", 1500)))
    before = summarize(eligible, baseline, 5200)
    after = summarize(eligible, candidate, 4800)
    assert (before.successful, before.timely_successful) == (900, 870)
    assert (after.successful, after.timely_successful) == (800, 750)
    assert (before.all_p95_ms, before.successful_p95_ms) == (9000, 5000)
    assert (after.all_p95_ms, after.successful_p95_ms) == (4000, 11000)
    assert after.cost_per_attempt < before.cost_per_attempt
    assert after.cost_per_success > before.cost_per_success

    all_failed = summarize({1}, {1: Outcome("failed", 1000)}, 5)
    assert all_failed.cost_per_success is None and all_failed.successful_p95_ms is None
    exact_deadline = summarize({1}, {1: Outcome("useful", DEADLINE_MS)}, 5)
    assert exact_deadline.timely_successful == 1
    try:
        summarize(eligible, {1: baseline[1]}, 5200)
    except ValueError as error:
        assert str(error) == "expected one terminal outcome for every eligible attempt"
    else:
        raise AssertionError("accepted an incomplete outcome sample")

    for name, row in (("Baseline", before), ("Candidate", after)):
        print(f"{name}: {row.successful}/{row.attempts} useful, "
              f"{row.timely_successful}/{row.attempts} timely useful")
        print(f"  ${row.cost_per_attempt:.4f}/attempt, ${row.cost_per_success:.4f}/success, "
              f"p95 all {row.all_p95_ms} ms, useful {row.successful_p95_ms} ms")


if __name__ == "__main__":
    main()
