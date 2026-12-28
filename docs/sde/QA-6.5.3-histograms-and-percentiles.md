<a id="topic-6-5-3"></a>
# 6.5.3 Histograms and percentiles

After Guide restores the stream flush behavior, interrupted answers decline. Several employees in the office still report a long wait for the last line. Each Guide replica can report its own p97, but one replica handled nine times as many completions as the other. What should the combined latency chart show?

## 6.5.3.1 Keep the counts that can be combined

A **percentile** picks a position in the ordered observations. With 100 observed durations, the nearest-rank p97 is the 97th value after sorting from fastest to slowest. [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) implements that calculation on raw values. A service may aggregate durations without saving every individual observation. To do that, agree on boundaries and count how many observations fall at or below each one. This is a **cumulative histogram**.

Here are illustrative counts of completed Guide streams from a settled cohort. Read across a row. A duration of exactly eight seconds belongs in the eight-second bucket and every bucket above it. `+Inf` represents the unbounded final bucket.

| Successful streams | At most 1 s | At most 4 s | At most 8 s | At most 12 s | All |
| --- | ---: | ---: | ---: | ---: | ---: |
| Replica A | 80 | 90 | 90 | 90 | 90 |
| Replica B | 0 | 2 | 5 | 10 | 10 |
| Combined | 80 | 92 | 95 | 100 | 100 |

Each column answers the same question on both replicas. Add its counts before asking where the 97th completion falls. It comes after the first 95 at or below eight seconds, and before the 100th at or below twelve. The histogram narrows the location to the interval above eight and at or below twelve seconds. Computing p97 on each replica discards those counts. Even a weighted average of the two reported p97 values cannot reconstruct the 97th position in the pooled observations.

## 6.5.3.2 Interpret the estimate and the threshold separately

Prometheus uses linear interpolation inside a classic histogram bucket. This spreads the bucket's count evenly across its width for the estimate. There are five completions above eight and at or below twelve seconds. The target rank lies two into those five, so the estimate is `8 + (2 / 5) * (12 - 8) = 9.6` seconds. All five could really have finished at 11.9 seconds, and the estimate would still be 9.6. Bucket spacing determines how tightly that estimate constrains the real duration.

For the question “How many finished successfully within eight seconds?” the bucket gives exactly 95 for this fixture, with no guess about where observations fall. If the cohort had 105 eligible attempts because five more ended in interruption, the timely success fraction would be `95 / 105`, about 90.5%. The successful-only p97 and the all-attempt fraction answer different engineering questions. An increase in failures can remove slow attempts from the successful-only chart and make it appear faster.

## 6.5.3.3 Ask Prometheus to merge compatible buckets

Suppose `guide_success_duration_seconds` is instrumented as a classic histogram for successful terminal responses with matching buckets on each replica. In Prometheus Query Language, or PromQL, the exported bucket series carry the label `le`, meaning “less than or equal to” the named bound. `rate` calculates each bucket counter's per-second rate over a trailing interval and handles counter resets before aggregation. `sum by (le)` pools corresponding buckets, and `histogram_quantile` estimates the combined p97.

```promql
histogram_quantile(
  0.97,
  sum by (le) (rate(guide_success_duration_seconds_bucket[10m]))
)
```

The query works on observed counter rates. Scrape cadence, extrapolation, and missing samples can make its window differ from a hand-counted arrival cohort. During a rollout, merge histograms with matching bucket boundaries or isolate the configurations until they match. If the desired rank falls in the unbounded bucket, Prometheus returns the highest finite bound for a classic histogram. A p97 exactly at that bound can represent overflow, so inspect the difference between the all count and the highest finite bucket.

A Prometheus **summary** can publish quantile estimates computed in the instrumented process. Its count and sum can be aggregated, but precomputed quantile samples don't carry the bucket counts needed for fleet-wide quantiles. Prometheus **native histograms** encode a distribution as a composite sample and use a different aggregation form. For this lesson, classic buckets make each count visible and give Guide a boundary exactly at its eight-second commitment.

## 6.5.3.4 Try it when everything in the tail looks the same

Suppose the five completions above eight seconds had taken 90 seconds and the histogram still used twelve seconds as its highest finite boundary. What would the p97 query report? Can you still compute the timely success fraction?

The p97 would fall in the unbounded bucket and Prometheus would return 12 seconds. That is the last finite boundary, and the gap between the 12-second and all buckets would show that five completions exceeded it. The eight-second bucket still contains 95 successes, so the timely fraction for 105 eligible attempts stays `95 / 105`. A higher finite boundary would tell you more about the long tail. [6.5.4](QA-6.5.4-cardinality-cost.md#topic-6-5-4) counts what it costs to preserve those extra boundaries across metric dimensions.

## Sources

- [Prometheus Histograms and Summaries](https://prometheus.io/docs/practices/histograms/) explains cumulative buckets, threshold fractions, and the limits of aggregating quantiles from summaries.
- [Prometheus Query Functions](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile) documents interpolation, aggregation syntax, and the unbounded-bucket case.
- [Prometheus Query Functions for Rate](https://prometheus.io/docs/prometheus/latest/querying/functions/#rate) explains extrapolation and the order of per-series rate and aggregation.

Verified on: 2026-12-28
