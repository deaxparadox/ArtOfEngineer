"""Compare reviewed, synthetic outcomes for two Guide selectors."""

from dataclasses import dataclass
from random import Random
from statistics import mean, quantiles


@dataclass(frozen=True)
class Outcome:
    case_id: str
    category: str
    baseline: bool
    candidate: bool


# Each tuple counts (both pass, neither passes, gain, loss).
FIXTURE_COUNTS = {
    "ordinary": (20, 2, 8, 1),
    "revision": (5, 2, 2, 1),
    "permission": (5, 1, 0, 3),
}


def fixture():
    patterns = ((True, True), (False, False), (False, True), (True, False))
    rows = []
    for category, counts in FIXTURE_COUNTS.items():
        case_number = 0
        for (baseline, candidate), count in zip(patterns, counts, strict=True):
            for _ in range(count):
                case_number += 1
                rows.append(Outcome(f"{category}-{case_number}", category,
                                    baseline, candidate))
    return rows


def inspect_pairs(rows):
    if not rows or len({row.case_id for row in rows}) != len(rows):
        raise ValueError("expected one reviewed pair per distinct case")

    differences = [int(row.candidate) - int(row.baseline) for row in rows]
    baseline_passes = sum(row.baseline for row in rows)
    candidate_passes = sum(row.candidate for row in rows)
    gains = differences.count(1)
    losses = differences.count(-1)
    return baseline_passes, candidate_passes, gains, losses, differences


def percentile_interval(differences, *, resamples=10_000, seed=42):
    if len(set(differences)) < 2:
        return None
    rng = Random(seed)
    simulated_means = [
        mean(rng.choices(differences, k=len(differences)))
        for _ in range(resamples)
    ]
    cuts = quantiles(simulated_means, n=40, method="inclusive")
    return cuts[0], cuts[-1]


def main():
    rows = fixture()
    for category in (*FIXTURE_COUNTS, "all"):
        group = rows if category == "all" else [
            row for row in rows if row.category == category
        ]
        baseline, candidate, gains, losses, differences = inspect_pairs(group)
        print(f"{category}: {baseline}/{len(group)} -> {candidate}/{len(group)}, "
              f"gains={gains}, losses={losses}, change={100 * mean(differences):+.1f} pp")

    assert (baseline, candidate, gains, losses) == (35, 40, 10, 5)
    assert mean(differences) == (gains - losses) / len(rows)
    low, high = percentile_interval(differences)
    assert low < 0 < high
    assert percentile_interval([0, 0, 0]) is None
    print(f"Illustrative 95% interval: [{100 * low:+.1f}, {100 * high:+.1f}] pp")


if __name__ == "__main__":
    main()
