<a id="topic-6-11-2"></a>
# 6.11.2 Report cost per successful task alongside quality and tail latency

The Guide team tries a cheaper routing configuration. Its daily allocated spend falls from $52 to $48 for the same 1,000 eligible questions. The latency dashboard improves too. Then a reviewer opens a Saturday access transcript. The caller got a fast reply that omitted the approver despite having readable evidence. Others got early failures during the busy part of the test. The costs went down. What did the team actually get for them?

## 6.11.2.1 Decide what one successful task buys

A **task** is the user's original intent at the application boundary. A badge lookup that requires two model calls and a retry is still one attempt at that task. The accounting from [6.11.1](QA-6.11.1-account-for-the-full-workflow-cost.md#topic-6-11-1) preserves the cost of every paid call and the resources that supported it. The attempt ledger preserves the task once, before any calls begin. Use that original ID to attach the terminal observation, including failures that never reached a provider. If ingestion and shared capacity are included in one configuration's service total, apply the same cost basis to the other configuration. Here the $4 saving comes from the serving portion. The $20 for refresh, storage, and allocated worker capacity is the same in each fixture.

Define success using the same reviewed task rules in both configurations. On an answerable Saturday request, Guide needs the badge duration and authorized evidence for the approver. For a restricted caller, the accepted answer may give the duration and say it cannot verify the approver. An unjustified refusal on an answerable case fails the task. On the read-only cohort here, assign one of three labels. **Useful** answers complete the expected handling under the quality and permission rules. **Unhelpful** answers arrive but fail those rules. **Failed** attempts end before usable delivery, such as an interruption or timeout. [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3) shows how to assess the claims in a completed answer. For a workflow that creates a draft, extend the rubric to the verified state and side effects from [6.9.5](QA-6.9.5-stage-evaluation-and-production-regressions.md#topic-6-9-5).

Two divisions answer distinct questions. Divide the full attributed spend by all eligible attempts to see what starting a task cost on average. Divide that **same** spend by the number of useful completions to see what the service paid for each obtained outcome. The second calculation includes resources spent on unsuccessful work because they were required to serve the cohort. A successful-only numerator would hide the price of rejected and failed work.

In this synthetic day the baseline's 1,000 requests include 900 useful completions. The candidate's same-size cohort includes 800. Cost per attempt falls from `$52 / 1,000 = $0.052` to `$48 / 1,000 = $0.048`. Spend per successful task moves from about `$52 / 900 = $0.0578` to `$48 / 800 = $0.0600`. The lower-cost configuration lost enough useful results to reverse the comparison.

## 6.11.2.2 Read the tail beside the outcome count

**Tail latency** describes slow outcomes near the end of the ordered durations. The 95th percentile, written **p95**, uses the nearest-rank convention from [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3). Sort a list of `n` durations and use the observation at rank `ceil(0.95 × n)`, where `ceil` rounds up and ranks start at one. Measure from the original eligible arrival to its terminal result or terminal failure. A retry belongs inside that measurement. A first streamed sentence establishes progress, and the full task requires its terminal result.

The fixture gives every attempt a measured synthetic terminal duration, grouped below. A useful but late answer can still count toward cost per successful task. The exercise reports the subset that also arrived within eight seconds as **timely useful success**. Keep the full eligible count as its denominator. This analytical metric combines quality and time for the exercise. Guide's defined operational objectives are measured on their own terms in [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9).

| Outcome | Baseline count and duration | Candidate count and duration |
| --- | --- | --- |
| Useful within eight seconds | 870 at 5 s | 750 at 4 s |
| Useful after eight seconds | 30 at 9 s | 50 at 11 s |
| Delivered but unhelpful | 50 at 4 s | 70 at 3 s |
| Delivery failed | 50 at 10 s | 130 at 1.5 s |

For the candidate, the first 200 ordered outcomes are the fast failures and unhelpful replies. The next 750 are useful results at four seconds. The 950th observation therefore lands at four seconds. Now look only at useful outcomes. The 760th of those 800 observations lands among the 50 slow successes, at eleven seconds. That is how the all-outcome p95 can fall as the successful tail gets worse. Even the successful-only p95 needs the useful count beside it. The conditional percentile describes people who got a useful answer, while the count gives the size of that group.

| Measure | Baseline | Candidate |
| --- | ---: | ---: |
| Spend for the cohort | $52.00 | $48.00 |
| Cost per eligible attempt | $0.0520 | $0.0480 |
| Cost per successful task | $0.0578 | $0.0600 |
| Useful completion rate | 900/1,000 (90%) | 800/1,000 (80%) |
| Timely useful success rate | 870/1,000 (87%) | 750/1,000 (75%) |
| p95 through any terminal outcome | 9 s over 1,000 attempts | 4 s over 1,000 attempts |
| p95 among useful completions | 5 s over 900 successes | 11 s over 800 successes |

## 6.11.2.3 Compute the report from the eligible attempt ledger

Start from the accepted list of eligible IDs. Match each to one reviewed terminal outcome. A known timeout has a failure label and elapsed time. An absent record is a measurement gap. The example rejects a missing or extra ID so it cannot make the candidate look better by dropping its hardest cases. Likewise, production reports should track spend that is still provisional and any labels or timing that have yet to arrive. Close the cohort after enough time for terminal observations and billing records to settle, or mark the report provisional with coverage counts.

This fragment builds the successful sample before either conditional division or percentile. Each timestamp is an elapsed duration. The Boolean comparison contributes one for an outcome that meets the eight-second deadline, including exactly eight seconds.

```python
useful_times = [row.elapsed_ms for row in outcomes.values() if row.status == "useful"]
successful = len(useful_times)
timely_successful = sum(ms <= DEADLINE_MS for ms in useful_times)
```

For the baseline these steps retain 900 durations, of which 870 meet the deadline. The rank for the successful p95 is `ceil(0.95 × 900) = 855`, so it lands among the 870 five-second answers. An all-failure cohort still has spend, eligible attempts, and measurable terminal durations. Its cost per success and successful-only percentile are undefined. Preserve both as missing values in the report and display the zero success count.

Run `python code/6.11.2/task_economics.py` from `docs/sde` with Python 3.13. `fixture` expands each count into separate synthetic records and assigns IDs with `enumerate(..., start=1)`. The separate `eligible` set defines the expected coverage. The script uses `Decimal` to convert the reconciled spend in US cents into dollar ratios and formats the results to four decimal places. The percentile calculates an integer ceiling using `(95 * n + 99) // 100` and subtracts one to index the sorted list. [task_economics.py](code/6.11.2/task_economics.py)

```python file=task_economics.py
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
```

The executed example reproduced both rows of the comparison. It also checked a zero-success cohort, a success exactly at the deadline, and a missing outcome ledger. All values come from the fixtures. The experiment demonstrates the accounting and reporting choices with no live model or latency measurements.

## 6.11.2.4 Decide whether there is a saving you can ship

For a real comparison, choose the cost scope, task mix, and quality and latency gates before reading the result. For an offline test, use the same cases, workload assumptions, and rubric under both configurations. Compare separately by task and important cohorts such as permission-sensitive questions. A route that sees easier questions can have a better observed cost per success for reasons unrelated to its configuration. [6.9.3](QA-6.9.3-controlled-paired-evaluation.md#topic-6-9-3) shows how to preserve paired comparisons and report uncertainty. For a live comparison, check eligibility and traffic mix and assign costs under the same measured or modeled allocation rule. Calculate combined cost per success from total scoped spend and total useful outcomes. Averaging subgroup ratios would give a small group the same weight as a large one.

If only a sample of answers can be reviewed, report what was sampled, how it was selected, and the uncertainty of any estimated useful count. Review missing and severe cases explicitly. A simple count of favorable feedback is a different denominator. Keep permission and integrity gates independent of the spend decision, as in [6.9.4](QA-6.9.4-judge-calibration-release-and-rollback.md#topic-6-9-4). In the teaching case, the candidate loses on cost per successful task and degrades both usefulness and the successful tail. Treat the $4 drop as a lead for diagnosing the route. The outcome report gives the team a reason to withhold the change while it inspects why more attempts failed.

## 6.11.2.5 Try it at the break-even point

If the candidate still costs $48 for 1,000 eligible attempts, how many useful completions would make its cost per success at least as good as the baseline? Would that count by itself clear the change?

**Worked answer.** Set `$48 / successes ≤ $52 / 900`. Multiplying through gives at least `48 × 900 / 52`, about `830.77`, so the smallest whole count is 831. Compare the unrounded ratios to determine the threshold. The candidate can reach 831 and still deliver fewer useful outcomes overall, fail on permission-sensitive tasks, or miss the tail requirement. Apply the predeclared checks to those outcomes separately.

Follow the money to the outcome the caller needed. When useful answers become rarer or take longer to arrive, that change belongs beside any reduction in spend.

## Sources

- [Unit Economics](https://www.finops.org/framework/capabilities/unit-economics/). The FinOps Foundation distinguishes resource-efficiency costs from costs tied to business outcomes and describes comparable cost and value periods.
- [Service Level Objectives](https://sre.google/sre-book/service-level-objectives/). The Google SRE book discusses defining user-facing indicators and using percentiles to capture the tail of latency distributions.
- [NIST/SEMATECH e-Handbook, Percentiles](https://www.itl.nist.gov/div898/handbook/prc/section2/prc262.htm). Defines ordered observations and percentiles and explains differences among estimation conventions.

Verified on: 2026-12-28
