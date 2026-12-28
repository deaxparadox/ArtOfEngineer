<a id="topic-6-5-7"></a>
# 6.5.7 Tracing and sampling

Guide's monitoring identifies six failed streams in a quiet region. The corresponding terminal logs have trace IDs. The trace store has none of those six traces. Before concluding that propagation broke, check the sampling policy. Guide kept about one trace in a hundred.

## 6.5.7.1 Decide early and preserve the choice across services

**Sampling** selects a portion of telemetry to retain. With **head sampling**, Guide decides near the beginning of the trace. A consistent probability rule can select using the trace ID, and a parent-based policy lets downstream spans follow the upstream decision. This makes it possible to keep the whole path for a selected execution, assuming instrumentation, propagation, and delivery all work. If each service independently keeps one request in a hundred, the estimate of storage looks similar but retained segments often belong to different requests.

To see what this buys for the six failures, assume independent, uniform 1% selection and no delivery loss. Each has probability 0.99 of being omitted. Multiplying that chance for all six gives `0.99 ** 6`, about 94%. An empty result is unsurprising even with perfectly functioning propagation. Head sampling is inexpensive because rejected traces need not produce recorded, exported spans. The early decision knows nothing about an interruption that happens five seconds later.

## 6.5.7.2 Wait long enough to recognize a useful failure trace

**Tail sampling** bases the decision on spans collected after enough of the execution has arrived. For Guide, retain every observed trace whose outer span says the stream was interrupted, retain very slow completions, and keep a small random share of other executions for comparison. Mark interruption explicitly using a bounded terminal outcome attribute or an error status that matches the policy. The sampled trace in [6.5.1](QA-6.5.1-logs-metrics-traces-and-correlation.md#topic-6-5-1) becomes useful because it contains both the last write and the model's continued output.

```text
edge spans ----+
               +-> route by trace ID -> wait -> keep or drop
worker spans --+                            |
                                            +-> trace store
```

Spans from the same trace must reach the same decision point. If two sampler instances each receive half the trace, the one that sees the failure may keep the outer span while the one that saw the model activity drops the evidence we need. The Collector's tail sampler buffers spans and makes its decision after a configured wait, with details depending on its strategy. The window needs to account for application duration and differences in delivery time from each service. If a required span arrives late, the decision may already have been made without it.

If 100 new traces per second reach one sampler and each waits roughly ten seconds, begin capacity planning with about 1,000 pending trace groups in steady traffic. This is an estimate of groups, not bytes. Span counts, payload sizes, arrival bursts, decision caches, and retries affect memory. Check late arrivals, traces evicted before a decision, and exporter loss. If the SDK already dropped 99% at the head, the tail sampler can find failures only among the 1% that reach it.

## 6.5.7.3 Leave counting to a signal that observes every eligible attempt

If the sampler saves all observed failures and 1% of ordinary successes, errors will be overrepresented in retained traces. Imagine 100 failures and 9,900 successes. The sampler keeps the 100 failures and, on average, 99 successes. About half of that sampled population fails while the actual failure fraction is 1%. Derive incident rates and service objectives from terminal outcome counters or reconciled records designed to cover eligible attempts. Use the selected traces to investigate how they failed.

## 6.5.7.4 Try it with a late result

The policy keeps interrupted streams, but sets a five-second decision wait. The sampler sees an early retrieval span arrive at one second after the request began. The terminal edge span arrives at eight seconds. Why might Guide still lose the failure trace?

With a decision window starting at first receipt, the sampler can decide at about six seconds after the request began. At that point it only knows retrieval completed. Compare the distribution of first-to-terminal span arrival gaps with the decision window, and examine the sampler's late-arrival evidence. The arrival gap may be larger than the time difference in the spans themselves. [6.5.8](QA-6.5.8-opentelemetry.md#topic-6-5-8) follows the spans from Python through the telemetry pipeline that transports them.

## Sources

- [OpenTelemetry Sampling](https://opentelemetry.io/docs/concepts/sampling/) compares head and tail decisions and explains the cost and limitations of combining them.
- [OpenTelemetry Tracing SDK Specification](https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampling) defines sampler decisions and parent-based behavior.
- [OpenTelemetry Collector Contrib Tail Sampling Processor](https://raw.githubusercontent.com/open-telemetry/opentelemetry-collector-contrib/main/processor/tailsamplingprocessor/README.md) documents trace routing, buffering, decision timing, and late-span handling.

Verified on: 2026-12-28
