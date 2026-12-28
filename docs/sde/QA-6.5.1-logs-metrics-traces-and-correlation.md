<a id="topic-6-5-1"></a>
# 6.5.1 Logs, metrics, traces, and correlation

An employee asks Guide which supervisor can approve weekend access. The browser starts showing an answer, then stops halfway through. A colleague gets a complete answer to the same question. Near the same time, the retrieval service reports a timeout. Did that timeout break the first answer, or did it belong to someone else's request?

Keep that question in mind as we build the evidence for a hypothetical Guide incident. [6.2.5](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5) established the boundary. The HTTP status describes the response that began, and the final application event says whether Guide finished the stream. Here we need to connect an interrupted stream to the work that produced it.

## 6.5.1.1 Measure the symptom and choose an attempt

A **metric** is a measurement we can compare or aggregate over time. A **counter** accumulates events, so its increase over a window tells us how many events were counted. Guide received 1,000 eligible attempts, valid and authorized questions within its agreed workload, during ten minutes. Every arrival in that group has since reached a known outcome. Fifty streams end early after sending HTTP 200, the initial success status. The remaining 950 finish. The interruption fraction is 50 divided by 1,000, or 5%. Separate counts by a stable operation such as `questions` and outcomes such as `complete` and `interrupted` so the same calculation works across replicas.

A **log** is a record of an individual event. The metric gives us a reason to look at the incident window. A search for `event=question.finished` and `outcome=interrupted` gives us a record to investigate. The timestamp helps us find the window, and the reason `proxy_read_timeout` tells us who observed the stream end and why. We still need to see what the application was doing while the proxy waited. During busy traffic, two unrelated operations can occur in the same millisecond.

## 6.5.1.2 Follow the work through the services

A **trace** records related work across one execution. A **span** describes an individual timed operation and can point to the span that caused it. The **trace ID** groups spans across services. A **span ID** identifies a particular operation inside it. On an internal HTTP call, the caller can put this context in a standard header named `traceparent`. The receiver extracts it and creates its own span with the same trace ID and the caller's span as its parent. This passing of context is called **propagation**.

Here the letters stand in for the real identifiers. The indented lines show instrumented work under the proxy's span. The right-hand notes are individual events observed during that work.

```text
trace A
  span P  proxy question        stream closed at +5.0 s
    span G  Guide stream        only write at +1.0 s
      span R  retrieve          completed at +0.2 s
      span M  read model        output arrived at +3.2 s

trace B
  span J  retrieve              search timed out
```

The retrieval warning is in trace B. The spans for A show that retrieval returned and the model was still supplying output during a gap in writes to the proxy. Now compare a healthy trace from the same route. If the healthy request writes subsequent content promptly with a similar provider output pattern, inspect the app's flush behavior and proxy read timeout together. The trace narrows the hypothesis. A controlled replay under the two configurations can establish whether buffering produces the failure.

Use parent links and per-process elapsed times when machines disagree about the current time. In the example the times are illustrative offsets from one shared origin. Production spans may overlap, so adding child durations can count the same time twice. Trace context is correlation metadata. Keep permission and tenant identity in authenticated application context, and enforce your policy for incoming context and what may leave your services.

## 6.5.1.3 Keep the route from the chart to the evidence

Have the terminal event carry the trace ID and, where available, the current span ID. Give the support team an approved way to look up an opaque attempt ID when a browser report cannot carry tracing context. An attempt ID identifies the product's counted request. It can be useful even when an execution trace is missing. A retry to the provider belongs to the same Guide attempt but can have its own span. A new client attempt is counted separately under this measurement contract.

Store the per-attempt identifiers on individual records. A counter with a distinct label for every trace ID would keep creating new time series and defeat the aggregation that led us here. If the trace was sampled out, meaning it was deliberately omitted to manage volume, a well-chosen log can still tell us the outcome and the last stage observed. Check the signal collection path too. A missing trace gives no evidence that the work was skipped.

## 6.5.1.4 Try it when the parent link is missing

The terminal log contains trace A. The retrieval service logs a timeout in the same second but records no trace ID. What can you conclude, and which change would make the next investigation easier?

The timestamp makes this timeout a candidate. It does not tie the timeout to trace A. Inspect whether the caller injected the header, whether an intermediary forwarded it, and whether the receiving instrumentation extracted it before opening its span. Add correlation fields to the retrieval log from the active span. With those in place, the same search can distinguish a timeout inside A from one on another execution. [6.5.2](QA-6.5.2-structured-logging.md#topic-6-5-2) develops the event record these searches depend on.

## Sources

- [OpenTelemetry Signals](https://opentelemetry.io/docs/concepts/signals/) describes traces, metrics, and logs as telemetry signals.
- [OpenTelemetry Context Propagation](https://opentelemetry.io/docs/concepts/context-propagation/) explains how services continue a trace and how logs can carry the active trace and span identifiers.
- [W3C Trace Context](https://www.w3.org/TR/trace-context/#traceparent-header), November 2021 recommendation, specifies the header and its identifiers.
- [Prometheus Instrumentation](https://prometheus.io/docs/practices/instrumentation/#do-not-overuse-labels) explains the resource cost of a new series for each label set.

Verified on: 2026-12-28
