<a id="topic-6-6-6"></a>
# 6.6.6 Gating prompt and model changes

The shorter prompt in [6.6.1](QA-6.6.1-offline-vs-online-evaluation.md#topic-6-6-1) passes 92 of 100 reviewed cases, up from 90. On permission- or revision-sensitive questions, it falls from 15 passes to 13. The deployment pipeline currently checks only the overall pass count. If the team wants both more useful answers and safe policy handling, what should it ask the pipeline to enforce?

## 6.6.6.1 Decide which evidence can stop a release

A **release gate** is a documented condition that must be met before a change can advance. Decide its checks before seeing the candidate results. Some constraints are absolute within the tested sample. Guide blocks any observed use of ineligible context or prohibited tool action, even if other answers improve. For quality, it also requires no drop in overall and sensitive-case pass counts on the paired suite. The smaller group matters because an incorrect date or an answer beyond the caller's access can have serious consequences. A quality threshold and a permission boundary measure different things.

Guide's illustrative fixture also requires a p95 terminal duration of at most eight seconds and no increase in mean cost per evaluated attempt. The **95th percentile**, or p95, is the 95th ordered value in a 100-case set using the nearest-rank convention from [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3). Give elapsed time a common start and terminal boundary. Count failed attempts and their retries in the cost ledger so a configuration cannot look cheaper merely because failures disappeared from the accounting. The offline p95 measures these fixture durations. Guide still needs its separately defined production timely-success objective.

## 6.6.6.2 Keep the comparison and the release reproducible

Run baseline and candidate on identical case IDs, with the same authorized context or index snapshot, tool fixtures, and grading rubric. Keep the grader pinned and review its known failure types. Change one input when the goal is attribution. If a new prompt also needs a new model, test both separately where compatible and then together. [6.3.25](QA-6.3.25-eval-regression-after-prompt-model-change.md#topic-6-3-25) walks through that comparison. Store the effective prompt and model identifiers, system configuration, sources, grader, and case version with the result.

In the example, the aggregate gain clears the overall check. Thirteen passes in the same 20 sensitive cases fall below the baseline's fifteen, so the gate returns a blocker. Inspect the paired cases that flip from pass to fail. Suppose a repair restores those two cases while retaining the ordinary-case improvements. The revised total is 94, with sensitive cases back at 15. It can clear this quality gate if the remaining checks pass. With only 20 sensitive examples, a pass does not establish unchanged real-world quality. Inspect per-case changes, rerun unstable cases under a planned protocol, and give important cohorts enough reviewed coverage for the decision being made.

## 6.6.6.3 Run the gate on reviewed results

Each result includes an evaluated correctness flag, terminal milliseconds, synthetic cost units, and a separate boundary-violation flag. The fixture receives keyed case results that are already classified. The first check compares the case ID sets with the expected set. A missing answer or grading result blocks the decision before ratios or counts are computed. Otherwise the candidate could accidentally be scored on the easiest successful fixtures.

Then compare sums on the same sensitive group. This fragment uses `True` as 1 and `False` as 0. Because every case ID is present in both runs, the check can compare pass counts directly.

```python
if sum(candidate[case_id].correct for case_id in sensitive_cases) < sum(
    baseline[case_id].correct for case_id in sensitive_cases
):
    blocks.add("sensitive-case regression")
```

The script returns a set of explicit reasons to hold a change. Five results above eight seconds leave the 95th result in range. Six above eight seconds move the 95th result past the limit. The test also checks that a boundary violation blocks an otherwise passing candidate, and that a missing result blocks before comparison. Run `python code/6.6.6/release_gate.py` with the Python 3.13 standard library from `docs/sde`. These are deterministic, synthetic judgments and timings. The script neither generates answers nor deploys anything.

Runnable file [release_gate.py](code/6.6.6/release_gate.py).

```python file=release_gate.py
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
```

## 6.6.6.4 Decide how the gate continues after deployment

An offline pass can authorize a limited canary when the rest of the release process is ready. Name the owner who can pause or roll back exposure. Set a time and sample requirement for judging routine quality, and use immediate stop conditions for a verified permission breach or prohibited write. Monitor outcome completeness, latency, and cost during the canary, with scoped review of current answers. Restore a compatible known configuration if a stop condition fires and verify the affected live path. A rollback changes future requests. Follow the incident procedure for any action already taken or disclosure already made.

**Try it.** The candidate passes every offline check. During the canary, an independently reviewed answer reveals a policy passage outside the caller's authorization. The global pass rate remains higher than baseline. What happens next?

**Worked answer.** Pause candidate exposure and respond to the verified boundary violation. Preserve scoped evidence, identify whether retrieval, authorization, or another component permitted it, and verify the affected path under the restored configuration. The aggregate score cannot override a permission gate. If a release passes and quality changes weeks later, [6.6.7](QA-6.6.7-drift.md#topic-6-6-7) develops a test for what moved.

## Sources

- [OpenAI, Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) describes task-specific evaluation, held-out cases, and continuous checks on changes.
- [Google SRE Workbook, Canarying Releases](https://sre.google/workbook/canarying-releases/) explains staged exposure, comparing variants, and rollback.
- [NIST AI 600-1, Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf), 2024, discusses risk measurement, pre-deployment testing, and monitoring.

Verified on: 2026-12-28
