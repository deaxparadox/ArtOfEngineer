<a id="topic-6-5-4"></a>
# 6.5.4 Cardinality cost

Guide can now show how long a complete stream takes. A support engineer asks for a filter by trace ID so she can jump directly from a latency spike to a report. It sounds like one more field. On a metric, adding that field changes what gets stored for every observation.

## 6.5.4.1 Count combinations the system will actually expose

A **label** is a named dimension on a metric, such as `route="questions"`. Prometheus identifies a **time series**, a stream of samples over time, by the metric name and its full label set. For one label, **cardinality** counts distinct values. At the metric level, count the distinct label combinations that become series. As soon as Guide changes a label value, a new combination can become a new series.

For capacity planning, the team models three routes and two terminal outcomes on four replicas per region in two regions. Assume every route and outcome pair appears on every replica. That is `3 × 2 × (4 × 2) = 48` series for a single counter family. This uses eight replica placements in total. Counting eight replicas and then multiplying by two regions would count each placement twice. Likewise, a route that never runs in one region would lower the actual number. Verify the observed sets as well as the upper bound.

Suppose a classic duration histogram covers both outcomes, with the four finite boundaries in [6.5.3](QA-6.5.3-histograms-and-percentiles.md#topic-6-5-3). For one route, outcome, and replica combination, it has four finite bucket series, the `+Inf` bucket, a sum of durations, and a count. That gives seven standard series per combination, or `48 × 7 = 336` across the deployment. This estimate excludes optional exporter series such as creation timestamps. The failed-outcome histogram can explain how quickly a failure is returned. Keep those failures out of a query about successful duration.

## 6.5.4.2 Follow a new label through ingestion

Now add one unique trace ID per attempt. Assume 20,000 attempts per day, each observed once by the owning replica for this histogram. Each trace ID appears in one route, outcome, and replica combination, so the feature creates about 20,000 new combinations and up to 140,000 new histogram series per day if all are exposed and ingested. Multiplying 336 by 20,000 would assume every trace ID appears on every replica and route. The estimate of 140,000 measures new series over a day. Simultaneously active series depend on how long producers keep exporting them and the collection system's behavior.

Every additional series needs some bookkeeping for labels, samples, and indexing. Scrapes may become larger, queries may scan or group more series, and processes that hold label combinations in memory may grow. Rapid replacement of old values with new ones is **series churn**. It can be costly even if active series appear stable. Measure active and newly created series, sample ingestion, query duration, and exporter and backend resource use before and after changing labels. The series counts alone give no universal memory or pricing estimate.

## 6.5.4.3 Preserve the jump to one request

For Guide, use a route template such as `/questions/{question_id}` instead of putting each actual URL path in a label. Keep route, result class, and other bounded dimensions with known diagnostic value. If support needs to inspect one customer, scope the event search with the appropriate access controls. A stable category such as deployment region or an agreed service tier can expose cohort problems on the shared dashboard without assigning a permanent time series to every tenant.

The trace ID from [6.5.2](QA-6.5.2-structured-logging.md#topic-6-5-2) belongs in the individual log record. In Loki, a log backend, keep the ID in the record or supported structured metadata. Using it as an indexed stream label would create many short-lived log streams. To connect a metric to an example execution, an **exemplar** associates a particular measurement with context such as a trace ID without putting that ID in the series labels. The association is available only when the instrumentation and backend support the link and the referenced trace is retained.

## 6.5.4.4 Try it when all values are bounded

Guide adds three support tiers as a histogram label. Every existing combination sees all three tiers. How many series does this add? What could make the growth smaller in production?

The standard bucket, count, and sum series grow from 336 to `336 × 3 = 1,008`, an increase of 672. If a route serves only one tier, that route produces one tier combination per existing set of labels. The real number then falls below the full product. Pay for a dimension when its values correspond to a decision someone needs to make. [6.5.5](QA-6.5.5-red-vs-use.md#topic-6-5-5) makes those decisions concrete for service and resource dashboards.

## Sources

- [Prometheus Data Model](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels) defines how the metric name and label set identify a time series.
- [Prometheus Instrumentation](https://prometheus.io/docs/practices/instrumentation/#do-not-overuse-labels) discusses resource costs of label combinations.
- [Prometheus Exemplar Storage](https://prometheus.io/docs/prometheus/latest/feature_flags/#exemplars-storage) describes references to traces and bounded exemplar storage.
- [Grafana Loki Cardinality](https://grafana.com/docs/loki/latest/get-started/labels/cardinality/#avoiding-high-cardinality) explains how stream labels affect the index and where to place high-cardinality metadata.

Verified on: 2026-12-28
