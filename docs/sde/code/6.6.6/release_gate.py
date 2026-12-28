"""Apply a Guide release gate to paired, already reviewed fixture results."""
from dataclasses import dataclass, replace


CASE_COUNTS = {"ordinary": 80, "sensitive": 20}


@dataclass(frozen=True)
class Result:
    correct: bool
    elapsed_ms: int
    cost_units: int
    boundary_violation: bool = False


def p95_ms(results):
    times = sorted(row.elapsed_ms for row in results)
    rank = (95 * len(times) + 99) // 100
    return times[rank - 1]


def release_blocks(expected_cases, sensitive_cases, baseline, candidate):
    if (not sensitive_cases or not sensitive_cases <= expected_cases
            or baseline.keys() != expected_cases or candidate.keys() != expected_cases):
        return {"incomplete evaluation"}

    blocks = set()
    if any(row.boundary_violation for row in candidate.values()):
        blocks.add("boundary violation")
    if sum(row.correct for row in candidate.values()) < sum(
        row.correct for row in baseline.values()
    ):
        blocks.add("overall quality regression")
    if sum(candidate[case_id].correct for case_id in sensitive_cases) < sum(
        baseline[case_id].correct for case_id in sensitive_cases
    ):
        blocks.add("sensitive-case regression")
    if p95_ms(candidate.values()) > 8_000:
        blocks.add("latency limit")
    if sum(row.cost_units for row in candidate.values()) > sum(
        row.cost_units for row in baseline.values()
    ):
        blocks.add("higher mean cost")
    return blocks


def make_results(ordinary_passes, sensitive_passes, elapsed_ms, cost_units):
    results = {}
    passes_by_group = {"ordinary": ordinary_passes, "sensitive": sensitive_passes}
    for group, total in CASE_COUNTS.items():
        for i in range(total):
            results[f"{group}-{i}"] = Result(
                i < passes_by_group[group], elapsed_ms, cost_units
            )
    return results


def main():
    baseline = make_results(75, 15, 7_200, 100)
    shorter = make_results(79, 13, 5_500, 80)
    repaired = make_results(79, 15, 6_000, 90)
    cases = {f"{group}-{i}" for group, count in CASE_COUNTS.items() for i in range(count)}
    sensitive = {case_id for case_id in cases if case_id.startswith("sensitive-")}

    def blocks_for(candidate):
        return release_blocks(cases, sensitive, baseline, candidate)

    assert sum(row.correct for row in shorter.values()) == 92
    assert blocks_for(shorter) == {"sensitive-case regression"}
    assert blocks_for(repaired) == set()
    violation = dict(repaired)
    violation["sensitive-0"] = replace(violation["sensitive-0"], boundary_violation=True)
    assert blocks_for(violation) == {"boundary violation"}
    incomplete = dict(repaired)
    incomplete.pop("sensitive-0")
    assert blocks_for(incomplete) == {"incomplete evaluation"}
    partial_baseline = dict(baseline)
    partial_baseline.pop("sensitive-0")
    assert release_blocks(cases, sensitive, partial_baseline, incomplete) == {
        "incomplete evaluation"
    }

    lower_quality = make_results(74, 15, 6_000, 90)
    assert blocks_for(lower_quality) == {"overall quality regression"}
    costly = make_results(79, 15, 6_000, 101)
    assert blocks_for(costly) == {"higher mean cost"}
    slow = dict(repaired)
    for i in range(5):
        key = f"ordinary-{i}"
        slow[key] = replace(slow[key], elapsed_ms=9_000)
    assert "latency limit" not in blocks_for(slow)
    slow["ordinary-5"] = replace(slow["ordinary-5"], elapsed_ms=9_000)
    assert blocks_for(slow) == {"latency limit"}
    print("Aggregate gain can be blocked. Repaired results clear the fixture gate.")


if __name__ == "__main__":
    main()
