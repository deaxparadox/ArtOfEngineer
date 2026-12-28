<a id="topic-6-1-3"></a>
# 6.1.3 Measure latency percentiles

The regional dashboard in [Guide's incident](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1) shows a mean successful-answer time of about 2.09 seconds. The original path takes two seconds in this fixture. That sounds like a small slowdown until you find employees whose answers took nine seconds and two whose questions timed out. The average answers a question about total elapsed time spread over successful requests. The responder needs to know how often somebody waited much longer and where those users were.

## 6.1.3.1 Turn a wait into a position in the sample

Start with 100 successful questions. If every question takes two seconds, the mean is two seconds. If 90 take one second and ten take eleven seconds, the mean is still two seconds because `(90 × 1 + 10 × 11) / 100 = 2`. An employee receiving an eleven-second answer experiences a delay the mean cannot communicate. The slow end of the distribution is the **tail**.

A **percentile** describes a threshold in an ordered distribution. For the raw samples in this lesson, use the **nearest-rank** convention. Sort the times from shortest to longest. For percentile `p` and `n` observations, round `p × n / 100` up to a whole rank, then read the time at that position, counting from one. With this convention, at least the requested fraction of observations have a time at or below the returned threshold. Ties can put more observations under the threshold. Other estimators interpolate between adjacent ranks, which can produce different results, especially with small samples.

| Successful-answer sample | Mean | p50 | p95 | p99 |
| --- | ---: | ---: | ---: | ---: |
| 100 answers at 2 seconds | 2 s | 2 s | 2 s | 2 s |
| 90 answers at 1 second, 10 at 11 seconds | 2 s | 1 s | 11 s | 11 s |

**p50** is the 50th percentile. It describes the middle of the ordered sample under the chosen convention. In the uneven sample, the 50th answer is in the fast group. **p95** and **p99** mark the 95th and 99th percentiles. Both land in the slow group here. In a sufficiently large sample they can describe different parts of the tail. In a sample of ten, nearest-rank p95 and p99 both select the last observation. Put the observation count next to the percentiles so a single slow request does not read as a precise estimate of long-run behavior.

## 6.1.3.2 Rebuild Guide's dashboard with the right population

Use the full 10:05 to 10:15 UTC arrival window from [6.1.1](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1). Measure each eligible question from application arrival to terminal completion, with outcome recorded separately. Watch the same operation and region in both groups. For this reproducible fixture, take the 900 original-path completions as two seconds each. On the enabled path, 80 complete in two seconds, 12 in six seconds, and six in nine seconds. Two attempts time out at the exercise's 12-second deadline.

The enabled-path successful sample has 98 observations. After sorting, positions 1–80 are two seconds, 81–92 are six, and 93–98 are nine. The rank for p50 is 49. For p95 it is 94, because `0.95 × 98 = 93.1` rounds up, and for p99 it is 98. The original path dominates the combined distribution. After pooling both groups, positions 1–980 are two seconds, 981–992 are six, and 993–998 are nine. The pooled p99 lands at rank 989, in the six-second group.

| Question path | Successful observations | p50 | p95 | p99 | Successful within 8 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 900 | 2 s | 2 s | 2 s | 900 / 900 |
| Reranking enabled | 98 | 2 s | 9 s | 9 s | 92 / 100 |
| Pooled | 998 | 2 s | 2 s | 6 s | 992 / 1,000 |

The original and enabled p99s are 2 and 9 seconds. Averaging those two values gives 5.5 seconds. Weighting that average by successful observations gives about 2.69 seconds. Neither calculation locates position 989 in the pooled distribution. A percentile summarizes a position, so you need to combine the observations or a mergeable representation of their distribution before computing that position.

The percentiles in the table are conditional on successful completion. For the eight-second objective, the enabled numerator is 92 while the eligible denominator includes all 100 attempts. The timeout tells you when Guide stopped waiting. It gives no observation of how long a successful answer would have taken. Keep timeout and other failure counts visible, and count every failed eligible attempt as a miss for timely success. A dashboard could otherwise show a faster p99 merely because the slowest questions started failing.

## 6.1.3.3 Carry the same measurement into service telemetry

Storing and sorting every timing across all replicas can be expensive. A **histogram** groups observations by time ranges. For Guide, use consistent boundaries on all replicas that serve a comparable operation. For example, the cumulative counts for enabled-path successes at or below 2, 6, 8, and 10 seconds are 80, 92, 92, and 98. The cumulative count at eight seconds gives the exact number of successes within that boundary in the fixture. The 94th success lies somewhere above eight and at or below ten. The histogram alone cannot recover its exact nine-second value.

If Guide exposes a **classic Prometheus histogram** in seconds named `guide_question_success_duration_seconds`, the following query illustrates a per-path p99 for one region. A histogram bucket exposes an increasing count, and Prometheus's `rate` estimates its per-second increase over the past ten minutes. The `le` label holds the inclusive upper bound, so keeping it in the sum preserves the histogram while merging replica counts. The `rerank_path` label records the effective question path.

```promql
histogram_quantile(
  0.99,
  sum by (le, rerank_path) (
    rate(guide_question_success_duration_seconds_bucket{region="r1"}[10m])
  )
)
```

Prometheus estimates a quantile from bucket counts. In a finite bucket of a classic histogram it uses linear interpolation, effectively assuming observations are spread uniformly inside that bucket. Choose boundaries near the timing decisions the team cares about and use a boundary at eight seconds for the timely-success count. Measure total eligible outcomes over the same reporting definition and split them by actual question path. The query above is an instrumentation example. With counters recorded at completion it describes completions in the query window. To reconstruct the table's arrival window exactly, group terminal records by their arrival timestamps after every selected attempt has settled.

In an interview, ask for p50, p95, and p99 **with** request counts, failure counts, and the on-time fraction by region and exposure. A steady p50 and a rising p99 suggest you should look for a subset of slower requests. They do not tell you which stage caused it. For streaming questions, inspect time to the first answer content and time to the final successful response separately. Either can move while the other stays flat. Once you identify the affected group and timing boundary, use the [rule-out checks in 6.1.2](QA-6.1.2-rule-out-questions.md#topic-6-1-2) to localize the delay.

## 6.1.3.4 Reproduce the decision from raw attempt outcomes

Represent each eligible attempt with one entry. An integer is a successful completion time in milliseconds, where 1,000 milliseconds is one second. `None`, Python's marker for an absent value, stands for a timeout in this fixture. The eight-second threshold for timely success is stored as `TARGET_MS = 8_000`. The underscore in the number improves readability and leaves its value unchanged.

In this partial fragment, `attempts_ms` is the list for one cohort or the combined cohort. We remove missing successful times before sorting, while keeping the original list for the denominator.

```python
successful_ms = sorted(elapsed for elapsed in attempts_ms if elapsed is not None)
on_time = sum(elapsed <= TARGET_MS for elapsed in successful_ms)
```

The first line keeps every recorded successful time, including a possible zero. Testing `if elapsed` would also drop zero. In the second line, each comparison contributes one when it is true and zero when it is false. With the enabled fixture, the first line produces 98 values and the second counts 92 of them. `len(attempts_ms)` remains 100.

Now select a rank from the sorted list. This partial fragment assumes at least one successful time, as the complete function checks before using it.

```python
rank = (percentile * len(ordered_ms) + 99) // 100
return ordered_ms[rank - 1]
```

The `//` operator takes the integer quotient. Adding 99 before division by 100 rounds a nonnegative numerator up instead of down. For enabled p95, the numerator is `95 × 98 = 9,310`. Adding 99 gives 9,409, whose integer quotient with 100 is 94. Subtract one for Python's zero-based list indexing, so index 93 gives 9,000 milliseconds. Without rounding up, this input would select rank 93, which also contains nine seconds. At a group boundary the error becomes visible. With two observations of 2,000 and 6,000 milliseconds, rounding down for p99 would return the first time. The correct rank is two. With no successful times the function returns `None`, which records an undefined percentile rather than a zero-second success.

The complete standard-library example runs on Python 3.13 with no dependencies. From `docs/sde`, run `python code/6.1.3/latency_percentiles.py`. The assertions check the two cohorts, the pooled distribution, the equal-mean comparison, the inclusive target, and the empty and timeout-only cases. The rows it prints reproduce the incident table in milliseconds with the same outcome counts. They are calculations on synthetic records. [latency_percentiles.py](code/6.1.3/latency_percentiles.py)

```python file=latency_percentiles.py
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
```

## 6.1.3.5 Try it when the chart improves

Suppose the six nine-second successes on the enabled path now time out. The other attempts stay the same. Before running the example with the modified list, predict successful-only p95, the timely-success fraction, and the overall success fraction. What would you tell the incident lead?

**Worked answer.** There are 92 successes. Multiplying by 0.95 and rounding up gives rank 88, so p95 falls to six seconds. All 92 successes complete within eight seconds. The eligible population stays at 100, so timely success stays at 92%, while overall success drops from 98% to 92%. The six previously late answers have become failures. Report the change in outcomes before claiming an improvement from the latency chart.

Say what the user lost, then ask for evidence that would change your next action. A good latency measurement keeps the users who waited or failed visible through diagnosis and recovery.

## Sources

- NIST/SEMATECH, *e-Handbook of Statistical Methods*, section 7.2.6.2. Ranks, ordered observations, and the existence of multiple percentile estimators. [Percentiles](https://www.itl.nist.gov/div898/handbook/prc/section2/prc262.htm)
- Google, *Site Reliability Engineering*, Chapter 6 (2016). How averages can obscure tail latency and how counts at duration boundaries expose it. [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
- Prometheus documentation. Histogram aggregation, choosing boundaries, and quantile estimation error. [Histograms and summaries](https://prometheus.io/docs/practices/histograms/)
- Prometheus documentation. Classic histogram grouping, rate inputs, and interpolation for the quantile query. [Query functions](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile)

Verified on: 2026-12-28
